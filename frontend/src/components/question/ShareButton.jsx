import { useEffect, useRef, useState } from 'react';

import { Button } from '../ui/Button';
import { Icon } from '../ui/Icon';

export function ShareButton({ className = '' }) {
  const [status, setStatus] = useState('idle');
  const timerRef = useRef(null);

  useEffect(() => {
    return () => {
      if (timerRef.current) {
        clearTimeout(timerRef.current);
      }
    };
  }, []);

  const resetLater = () => {
    if (timerRef.current) {
      clearTimeout(timerRef.current);
    }
    timerRef.current = setTimeout(() => setStatus('idle'), 2500);
  };

  const handleShare = async () => {
    try {
      await navigator.clipboard.writeText(window.location.href);
      setStatus('copied');
      resetLater();
    } catch {
      setStatus('error');
      resetLater();
    }
  };

  return (
    <div className={className}>
      <Button variant="secondary" size="sm" onClick={handleShare}>
        <Icon name="share" className="h-4 w-4" />
        {status === 'copied' ? 'Ссылка скопирована' : 'Поделиться'}
      </Button>
      <span className="sr-only" role="status" aria-live="polite">
        {status === 'copied'
          ? 'Ссылка на вопрос скопирована в буфер обмена'
          : status === 'error'
            ? 'Не удалось скопировать ссылку'
            : ''}
      </span>
      {status === 'error' ? (
        <p className="mt-2 text-xs text-red-300">Не удалось скопировать ссылку</p>
      ) : null}
    </div>
  );
}
