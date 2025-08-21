import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Bot } from 'lucide-react'

export default function RobotControl({ buildings, selectedBuilding }) {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Robot Control</h2>
        <p className="text-muted-foreground">
          Manage and control robotic systems
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Robot Control System</CardTitle>
          <CardDescription>Advanced robot management coming soon</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-center h-64 text-muted-foreground">
            <div className="text-center">
              <Bot className="h-12 w-12 mx-auto mb-4" />
              <p>Robot control system under development</p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

