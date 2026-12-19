import { cn } from '@/lib/utils'

function Alert({ className, variant = 'default', ...props }) {
  return (
    <div
      role="alert"
      data-slot="alert"
      className={cn(
        'relative w-full rounded-lg border px-4 py-3 text-sm',
        variant === 'destructive' ? 'border-destructive/50 text-destructive' : 'bg-card text-card-foreground',
        className
      )}
      {...props}
    />
  )
}

function AlertDescription({ className, ...props }) {
  return (
    <div
      data-slot="alert-description"
      className={cn('text-muted-foreground text-sm', className)}
      {...props}
    />
  )
}

export { Alert, AlertDescription }
