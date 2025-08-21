import { cn } from "@/lib/utils"
import { forwardRef } from "react"
import { Loader2 } from "lucide-react"

const PremiumButton = forwardRef(({ 
  className, 
  variant = "primary", 
  size = "default", 
  loading = false,
  icon: Icon,
  iconPosition = "left",
  children, 
  ...props 
}, ref) => {
  const variants = {
    primary: "bg-blue-600 text-white hover:bg-blue-700 active:bg-blue-800 shadow-sm hover:shadow-md",
    secondary: "bg-white text-blue-600 border border-blue-600 hover:bg-blue-50 active:bg-blue-100",
    ghost: "bg-transparent text-blue-600 hover:bg-blue-50 active:bg-blue-100",
    success: "bg-green-600 text-white hover:bg-green-700 active:bg-green-800 shadow-sm hover:shadow-md",
    warning: "bg-amber-600 text-white hover:bg-amber-700 active:bg-amber-800 shadow-sm hover:shadow-md",
    danger: "bg-red-600 text-white hover:bg-red-700 active:bg-red-800 shadow-sm hover:shadow-md",
    outline: "bg-transparent border border-gray-300 text-gray-700 hover:bg-gray-50 active:bg-gray-100",
  }

  const sizes = {
    sm: "h-8 px-3 text-sm",
    default: "h-10 px-4 py-2",
    lg: "h-12 px-6 text-lg",
    xl: "h-14 px-8 text-xl",
  }

  return (
    <button
      className={cn(
        "inline-flex items-center justify-center rounded-lg font-medium transition-all duration-200 ease-out",
        "focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2",
        "disabled:opacity-50 disabled:cursor-not-allowed",
        "transform hover:scale-105 active:scale-95",
        variants[variant],
        sizes[size],
        className
      )}
      ref={ref}
      disabled={loading}
      {...props}
    >
      {loading && (
        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
      )}
      
      {Icon && iconPosition === "left" && !loading && (
        <Icon className="mr-2 h-4 w-4" />
      )}
      
      {children}
      
      {Icon && iconPosition === "right" && !loading && (
        <Icon className="ml-2 h-4 w-4" />
      )}
    </button>
  )
})

PremiumButton.displayName = "PremiumButton"

export { PremiumButton }

