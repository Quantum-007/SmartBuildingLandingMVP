import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Heart } from 'lucide-react'

export default function HealthTracking({ buildings, selectedBuilding }) {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Health Tracking</h2>
        <p className="text-muted-foreground">
          Monitor your health metrics and wearable data
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Health Tracking Dashboard</CardTitle>
          <CardDescription>Comprehensive health monitoring coming soon</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-center h-64 text-muted-foreground">
            <div className="text-center">
              <Heart className="h-12 w-12 mx-auto mb-4" />
              <p>Health tracking dashboard under development</p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

