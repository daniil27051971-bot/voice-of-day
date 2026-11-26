import { cn } from '../../utils/classes';
import { formatDate } from '../../utils/format';
import { Badge } from '../ui/Badge';
import { Card } from '../ui/Card';
import { Icon } from '../ui/Icon';

export function QuestionCard({ question, children, footer, headingLevel = 1, className }) {
  const isOpen = question.voting_state === 'open';
  const Heading = headingLevel === 2 ? 'h2' : 'h1';

  return (
    <Card className={cn('relative overflow-hidden', className)}>
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -right-24 -top-28 h-64 w-64 rounded-full bg-lime-400/10 blur-3xl"
      />

      <div className="relative">
        <div className="flex flex-wrap items-center gap-x-3 gap-y-2 text-sm text-zinc-400">
          <Badge tone="lime">{question.category.name}</Badge>
          <span className="inline-flex items-center gap-1.5">
            <Icon name="calendar" className="h-4 w-4" />
            {formatDate(question.publish_date)}
          </span>
          <Badge tone={isOpen ? 'sky' : 'neutral'}>{isOpen ? 'Открыт' : 'Завершён'}</Badge>
        </div>

        <Heading className="mt-4 text-balance text-2xl font-semibold tracking-tight text-white sm:text-3xl">
          {question.title}
        </Heading>

        {children ? <div className="mt-6">{children}</div> : null}

        {footer ? <div className="mt-6 border-t border-white/5 pt-5">{footer}</div> : null}
      </div>
    </Card>
  );
}
