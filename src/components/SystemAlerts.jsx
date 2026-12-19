import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { AlertTriangle } from 'lucide-react'

export default function SystemAlerts({ buildings, selectedBuilding }) {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">System Alerts</h2>
        <p className="text-muted-foreground">
          Monitor system notifications and alerts
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>System Alert Management</CardTitle>
          <CardDescription>Comprehensive alert management coming soon</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-center h-64 text-muted-foreground">
            <div className="text-center">
              <AlertTriangle className="h-12 w-12 mx-auto mb-4" />
              <p>System alert management under development</p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

