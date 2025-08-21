import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Dumbbell } from 'lucide-react'

export default function WorkoutTracking({ buildings, selectedBuilding }) {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Workout Tracking</h2>
        <p className="text-muted-foreground">
          Track your exercise and fitness goals
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Workout Tracking Dashboard</CardTitle>
          <CardDescription>Comprehensive fitness monitoring coming soon</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-center h-64 text-muted-foreground">
            <div className="text-center">
              <Dumbbell className="h-12 w-12 mx-auto mb-4" />
              <p>Workout tracking dashboard under development</p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

