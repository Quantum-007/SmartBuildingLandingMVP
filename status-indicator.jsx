import { cn } from "@/lib/utils"
import { CheckCircle, AlertCircle, XCircle, Clock, Zap } from "lucide-react"

export function StatusIndicator({ 
  status = "active", 
  label, 
  showIcon = true, 
  showPulse = false,
  size = "default",
  className 
}) {
  const statusConfig = {
    active: {
      color: "bg-green-500",
      textColor: "text-green-700",
      bgColor: "bg-green-50",
      icon: CheckCircle,
      label: label || "Active"
    },
    inactive: {
      color: "bg-gray-400",
      textColor: "text-gray-700",
      bgColor: "bg-gray-50",
      icon: Clock,
      label: label || "Inactive"
    },
    warning: {
      color: "bg-amber-500",
      textColor: "text-amber-700",
      bgColor: "bg-amber-50",
      icon: AlertCircle,
      label: label || "Warning"
    },
    error: {
      color: "bg-red-500",
      textColor: "text-red-700",
      bgColor: "bg-red-50",
      icon: XCircle,
      label: label || "Error"
    },
    charging: {
      color: "bg-blue-500",
      textColor: "text-blue-700",
      bgColor: "bg-blue-50",
      icon: Zap,
      label: label || "Charging"
    }
  }

  const sizes = {
    sm: "h-2 w-2",
    default: "h-3 w-3",
    lg: "h-4 w-4"
  }

  const config = statusConfig[status]
  const Icon = config.icon

  return (
    <div className={cn("inline-flex items-center gap-2", className)}>
      <div className="relative">
        <div 
          className={cn(
            "rounded-full",
            config.color,
            sizes[size],
            showPulse && "animate-pulse"
          )}
        />
        {showPulse && (
          <div 
            className={cn(
              "absolute inset-0 rounded-full animate-ping",
              config.color,
              "opacity-75"
            )}
          />
        )}
      </div>
      
      {showIcon && (
        <Icon className={cn("h-4 w-4", config.textColor)} />
      )}
      
      <span className={cn("text-sm font-medium", config.textColor)}>
        {config.label}
      </span>
    </div>
  )
}

export function StatusBadge({ 
  status = "active", 
  label, 
  size = "default",
  className 
}) {
  const statusConfig = {
    active: {
      color: "bg-green-100 text-green-800 border-green-200",
      label: label || "Active"
    },
    inactive: {
      color: "bg-gray-100 text-gray-800 border-gray-200",
      label: label || "Inactive"
    },
    warning: {
      color: "bg-amber-100 text-amber-800 border-amber-200",
      label: label || "Warning"
    },
    error: {
      color: "bg-red-100 text-red-800 border-red-200",
      label: label || "Error"
    },
    pending: {
      color: "bg-blue-100 text-blue-800 border-blue-200",
      label: label || "Pending"
    },
    success: {
      color: "bg-green-100 text-green-800 border-green-200",
      label: label || "Success"
    }
  }

  const sizes = {
    sm: "px-2 py-1 text-xs",
    default: "px-3 py-1 text-sm",
    lg: "px-4 py-2 text-base"
  }

  const config = statusConfig[status]

  return (
    <span 
      className={cn(
        "inline-flex items-center rounded-full border font-medium",
        config.color,
        sizes[size],
        className
      )}
    >
      {config.label}
    </span>
  )
}

