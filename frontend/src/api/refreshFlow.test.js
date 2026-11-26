import assert from 'node:assert/strict';
import test from 'node:test';

import { createRefreshFlow } from './refreshFlow.js';
import { clearAccessToken, getAccessToken } from './tokenStore.js';

function sequence(responses) {
  let index = 0;
  const calls = [];

  const requestRefresh = async () => {
    calls.push(index);
    const response = responses[Math.min(index, responses.length - 1)];
    index += 1;
    return response;
  };

  return { requestRefresh, calls };
}

function createWaitSpy() {
  const waits = [];
  return {
    waits,
    wait: async (ms) => {
      waits.push(ms);
    },
  };
}

const SUCCESS = { ok: true, data: { access_token: 'access-after-refresh' } };
const INVALID = { ok: false, code: 'invalid_refresh_token' };
const RACE = { ok: false, code: 'refresh_race' };
const REUSED = { ok: false, code: 'refresh_token_reused' };

test('invalid_refresh_token: one request, no wait, no retry, session ends', async () => {
  clearAccessToken();
  const { requestRefresh, calls } = sequence([INVALID]);
  const { waits, wait } = createWaitSpy();
  const flow = createRefreshFlow({ requestRefresh, wait });

  const result = await flow.refresh();

  assert.equal(calls.length, 1);
  assert.deepEqual(waits, []);
  assert.equal(result.status, 'failed');
  assert.equal(result.code, 'invalid_refresh_token');
  assert.equal(getAccessToken(), null);
});

test('refresh_race then 200: two requests, one 1000 ms wait, success', async () => {
  clearAccessToken();
  const { requestRefresh, calls } = sequence([RACE, SUCCESS]);
  const { waits, wait } = createWaitSpy();
  const flow = createRefreshFlow({ requestRefresh, wait });

  const result = await flow.refresh();

  assert.equal(calls.length, 2);
  assert.deepEqual(waits, [1000]);
  assert.equal(result.status, 'success');
  assert.equal(getAccessToken(), 'access-after-refresh');
});

test('refresh_race twice: exactly two requests and no third attempt', async () => {
  clearAccessToken();
  const { requestRefresh, calls } = sequence([RACE, RACE]);
  const { waits, wait } = createWaitSpy();
  const flow = createRefreshFlow({ requestRefresh, wait });

  const result = await flow.refresh();

  assert.equal(calls.length, 2);
  assert.deepEqual(waits, [1000]);
  assert.equal(result.status, 'failed');
  assert.equal(result.code, 'refresh_race');
  assert.equal(getAccessToken(), null);
});

test('refresh_token_reused: one request and no retry', async () => {
  clearAccessToken();
  const { requestRefresh, calls } = sequence([REUSED]);
  const { waits, wait } = createWaitSpy();
  const flow = createRefreshFlow({ requestRefresh, wait });

  const result = await flow.refresh();

  assert.equal(calls.length, 1);
  assert.deepEqual(waits, []);
  assert.equal(result.status, 'failed');
  assert.equal(result.code, 'refresh_token_reused');
});

for (const code of ['forbidden_origin', 'rate_limited', 'network_error']) {
  test(`${code}: one request, no retry`, async () => {
    clearAccessToken();
    const { requestRefresh, calls } = sequence([{ ok: false, code }]);
    const { waits, wait } = createWaitSpy();
    const flow = createRefreshFlow({ requestRefresh, wait });

    const result = await flow.refresh();

    assert.equal(calls.length, 1);
    assert.deepEqual(waits, []);
    assert.equal(result.status, 'failed');
    assert.equal(result.code, code);
  });
}

test('five concurrent calls share one request; a later call starts a new one', async () => {
  clearAccessToken();
  let calls = 0;

  const requestRefresh = async () => {
    calls += 1;
    const token = `token-${calls}`;
    await new Promise((resolve) => setTimeout(resolve, 10));
    return { ok: true, data: { access_token: token } };
  };

  const flow = createRefreshFlow({ requestRefresh });
  const results = await Promise.all(
    Array.from({ length: 5 }, () => flow.refresh()),
  );

  assert.equal(calls, 1);
  assert.ok(results.every((result) => result.status === 'success'));

  const secondRound = await flow.refresh();

  assert.equal(calls, 2);
  assert.equal(secondRound.status, 'success');
});

test('onSessionEnded fires once on final failure but not after a successful retry', async () => {
  clearAccessToken();
  let ended = 0;
  const first = createRefreshFlow({
    requestRefresh: sequence([RACE, SUCCESS]).requestRefresh,
    wait: async () => {},
    onSessionEnded: () => {
      ended += 1;
    },
  });

  await first.refresh();
  assert.equal(ended, 0);

  const second = createRefreshFlow({
    requestRefresh: sequence([RACE, RACE]).requestRefresh,
    wait: async () => {},
    onSessionEnded: () => {
      ended += 1;
    },
  });

  await second.refresh();
  assert.equal(ended, 1);
});
