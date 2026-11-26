import { useState } from 'react';

import { getBySlug, vote as voteRequest } from '../../api/questionsApi';
import { getErrorCode, getErrorMessage } from '../../utils/errors';
import { Alert } from '../ui/Alert';
import { FeedbackForm } from './FeedbackForm';
import { QuestionCard } from './QuestionCard';
import { GuestPrompt } from './GuestPrompt';
import { OptionList } from './OptionList';
import { ResultsBars } from './ResultsBars';
import { ShareButton } from './ShareButton';
import { VoteButton } from './VoteButton';

export function QuestionVote({
  question: initialQuestion,
  isGuest = false,
  next = '/',
  headingLevel,
  onVoted,
}) {
  const [question, setQuestion] = useState(initialQuestion);
  const [selectedId, setSelectedId] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState(null);
  const [guestPromptVisible, setGuestPromptVisible] = useState(false);
  const [newAchievements, setNewAchievements] = useState([]);

  const isOpen = question.voting_state === 'open';
  const canVote = isOpen && !question.has_voted;

  const handleVote = async () => {
    if (isGuest) {
      setGuestPromptVisible(true);
      return;
    }
    if (!selectedId || isSubmitting) {
      return;
    }

    setIsSubmitting(true);
    setError(null);

    try {
      const response = await voteRequest(question.id, selectedId);
      setQuestion((current) => ({
        ...current,
        has_voted: true,
        user_option_id: selectedId,
        results_visible: true,
        results: response.results,
      }));
      setNewAchievements(response.new_achievements ?? []);
      onVoted?.();
    } catch (voteError) {
      const code = getErrorCode(voteError);

      if (code === 'already_voted' || code === 'invalid_option') {
        try {
          const freshQuestion = await getBySlug(question.slug);
          setQuestion(freshQuestion);
        } catch {
          // Keep the original question if the refresh also failed.
        }
      }

      setError(getErrorMessage(voteError));
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="space-y-4">
      <QuestionCard
        question={question}
        headingLevel={headingLevel}
        footer={
          <div className="flex flex-wrap items-center justify-between gap-3">
            <ShareButton />
            <p className="text-sm text-zinc-500">
              {!question.results_visible
                ? 'Голосование открыто до 00:00 UTC'
                : isOpen
                  ? 'Результаты обновляются после каждого голоса'
                  : 'Голосование завершено — результаты открыты для всех'}
            </p>
          </div>
        }
      >
        {canVote ? (
          <div>
            <OptionList
              options={question.options}
              selectedId={selectedId}
              onSelect={setSelectedId}
              disabled={isSubmitting}
            />

            <div className="mt-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <VoteButton
                onClick={handleVote}
                disabled={!selectedId}
                loading={isSubmitting}
              />
              <p className="text-sm text-zinc-500">
                Результаты появятся после вашего голоса
              </p>
            </div>

            {guestPromptVisible ? <GuestPrompt next={next} className="mt-4" /> : null}
          </div>
        ) : null}

        {question.results_visible && question.results ? (
          <ResultsBars results={question.results} />
        ) : null}

        {error ? (
          <Alert tone="error" className="mt-4">
            {error}
          </Alert>
        ) : null}

        {newAchievements.length > 0 ? (
          <Alert tone="success" title="Новое достижение" className="mt-4">
            <ul className="space-y-1">
              {newAchievements.map((achievement) => (
                <li key={achievement.code}>
                  <span className="font-medium">{achievement.name}</span> —{' '}
                  {achievement.description}
                </li>
              ))}
            </ul>
          </Alert>
        ) : null}

        {question.has_voted ? (
          <div className="mt-6 border-t border-white/5 pt-5">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-zinc-400">
              Оценка вопроса
            </h2>
            <div className="mt-4">
              <FeedbackForm questionId={question.id} />
            </div>
          </div>
        ) : null}
      </QuestionCard>
    </div>
  );
}
