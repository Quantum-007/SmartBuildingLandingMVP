import { cn } from "@/lib/utils"
import { TrendingUp, TrendingDown, Minus } from "lucide-react"

export function MetricCard({ 
  title, 
  value, 
  change, 
  changeType = "neutral", 
  icon: Icon,
  className,
  trend = [],
  format = "number",
  ...props 
}) {
  const formatValue = (val) => {
    if (format === "currency") {
      return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD',
        minimumFractionDigits: 0,
        maximumFractionDigits: 0,
      }).format(val)
    }
    if (format === "percentage") {
      return `${val}%`
    }
    if (format === "number") {
      return new Intl.NumberFormat('en-US').format(val)
    }
    return val
  }

  const getTrendIcon = () => {
    if (changeType === "positive") return TrendingUp
    if (changeType === "negative") return TrendingDown
    return Minus
  }

  const getTrendColor = () => {
    if (changeType === "positive") return "text-green-600"
    if (changeType === "negative") return "text-red-600"
    return "text-gray-500"
  }

  const getBorderColor = () => {
    if (changeType === "positive") return "border-l-green-500"
    if (changeType === "negative") return "border-l-red-500"
    return "border-l-blue-500"
  }

  const TrendIcon = getTrendIcon()

  return (
    <div
      className={cn(
        "bg-white rounded-lg border-l-4 shadow-sm p-6 hover:shadow-lg transition-all duration-300 ease-out hover:-translate-y-0.5",
        getBorderColor(),
        className
      )}
      {...props}
    >
      <div className="flex items-center justify-between">
        <div className="flex-1">
          <p className="text-sm font-medium text-gray-500 mb-1">{title}</p>
          <p className="text-3xl font-bold text-gray-900 mb-2">{formatValue(value)}</p>
          
          {change && (
            <div className={cn("flex items-center text-sm", getTrendColor())}>
              <TrendIcon className="h-4 w-4 mr-1" />
              <span className="font-medium">{change}</span>
              <span className="text-gray-500 ml-1">from last month</span>
            </div>
          )}
        </div>
        
        {Icon && (
          <div className="flex-shrink-0 ml-4">
            <div className="p-3 bg-blue-50 rounded-full">
              <Icon className="h-6 w-6 text-blue-600" />
            </div>
          </div>
        )}
      </div>

      {trend && trend.length > 0 && (
        <div className="mt-4">
          <div className="flex items-end space-x-1 h-8">
            {trend.map((value, index) => (
              <div
                key={index}
                className={cn(
                  "bg-blue-200 rounded-sm flex-1 transition-all duration-300",
                  changeType === "positive" && "bg-green-200",
                  changeType === "negative" && "bg-red-200"
                )}
                style={{ height: `${(value / Math.max(...trend)) * 100}%` }}
              />
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

