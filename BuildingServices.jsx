import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Building } from 'lucide-react'

export default function BuildingServices({ buildings, selectedBuilding }) {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Building Services</h2>
        <p className="text-muted-foreground">
          Access building amenities and services
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Building Services Dashboard</CardTitle>
          <CardDescription>Building services and amenities coming soon</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-center h-64 text-muted-foreground">
            <div className="text-center">
              <Building className="h-12 w-12 mx-auto mb-4" />
              <p>Building services dashboard under development</p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

