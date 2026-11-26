import { Card } from '../ui/Card';

export function AuthShell({ title, subtitle, children, footer }) {
  return (
    <div className="container-page">
      <div className="mx-auto w-full max-w-md">
        <Card className="p-6 sm:p-8">
          <h1 className="text-2xl font-semibold tracking-tight text-white">{title}</h1>
          {subtitle ? <p className="mt-2 text-sm text-zinc-400">{subtitle}</p> : null}
          <div className="mt-6">{children}</div>
        </Card>

        {footer ? <div className="mt-6 text-center text-sm text-zinc-400">{footer}</div> : null}
      </div>
    </div>
  );
}
