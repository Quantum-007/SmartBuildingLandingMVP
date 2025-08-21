import { cn } from "@/lib/utils"
import { forwardRef } from "react"

const PremiumCard = forwardRef(({ className, children, variant = "default", hover = true, ...props }, ref) => {
  const variants = {
    default: "bg-white border border-gray-200 shadow-sm",
    elevated: "bg-white border border-gray-200 shadow-lg",
    metric: "bg-white border-l-4 border-l-blue-500 shadow-sm",
    success: "bg-white border-l-4 border-l-green-500 shadow-sm",
    warning: "bg-white border-l-4 border-l-amber-500 shadow-sm",
    danger: "bg-white border-l-4 border-l-red-500 shadow-sm",
    glass: "bg-white/80 backdrop-blur-sm border border-gray-200/50 shadow-lg",
  }

  const hoverEffects = hover ? "hover:shadow-lg hover:-translate-y-0.5 transition-all duration-300 ease-out" : ""

  return (
    <div
      ref={ref}
      className={cn(
        "rounded-lg p-6",
        variants[variant],
        hoverEffects,
        className
      )}
      {...props}
    >
      {children}
    </div>
  )
})

PremiumCard.displayName = "PremiumCard"

const PremiumCardHeader = forwardRef(({ className, children, ...props }, ref) => (
  <div
    ref={ref}
    className={cn("flex flex-col space-y-1.5 pb-4", className)}
    {...props}
  >
    {children}
  </div>
))

PremiumCardHeader.displayName = "PremiumCardHeader"

const PremiumCardTitle = forwardRef(({ className, children, ...props }, ref) => (
  <h3
    ref={ref}
    className={cn("text-xl font-semibold leading-none tracking-tight text-gray-900", className)}
    {...props}
  >
    {children}
  </h3>
))

PremiumCardTitle.displayName = "PremiumCardTitle"

const PremiumCardDescription = forwardRef(({ className, children, ...props }, ref) => (
  <p
    ref={ref}
    className={cn("text-sm text-gray-500 leading-relaxed", className)}
    {...props}
  >
    {children}
  </p>
))

PremiumCardDescription.displayName = "PremiumCardDescription"

const PremiumCardContent = forwardRef(({ className, children, ...props }, ref) => (
  <div
    ref={ref}
    className={cn("", className)}
    {...props}
  >
    {children}
  </div>
))

PremiumCardContent.displayName = "PremiumCardContent"

const PremiumCardFooter = forwardRef(({ className, children, ...props }, ref) => (
  <div
    ref={ref}
    className={cn("flex items-center pt-4", className)}
    {...props}
  >
    {children}
  </div>
))

PremiumCardFooter.displayName = "PremiumCardFooter"

export {
  PremiumCard,
  PremiumCardHeader,
  PremiumCardTitle,
  PremiumCardDescription,
  PremiumCardContent,
  PremiumCardFooter,
}

