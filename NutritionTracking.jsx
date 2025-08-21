import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Apple } from 'lucide-react'

export default function NutritionTracking({ buildings, selectedBuilding }) {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Nutrition Tracking</h2>
        <p className="text-muted-foreground">
          Track your meals and nutrition analytics
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Nutrition Tracking Dashboard</CardTitle>
          <CardDescription>Comprehensive nutrition monitoring coming soon</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-center h-64 text-muted-foreground">
            <div className="text-center">
              <Apple className="h-12 w-12 mx-auto mb-4" />
              <p>Nutrition tracking dashboard under development</p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

