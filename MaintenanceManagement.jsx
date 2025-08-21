import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Wrench } from 'lucide-react'

export default function MaintenanceManagement({ buildings, selectedBuilding }) {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Maintenance Management</h2>
        <p className="text-muted-foreground">
          Manage maintenance requests and scheduling
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Maintenance Management System</CardTitle>
          <CardDescription>Comprehensive maintenance management coming soon</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-center h-64 text-muted-foreground">
            <div className="text-center">
              <Wrench className="h-12 w-12 mx-auto mb-4" />
              <p>Maintenance management system under development</p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

