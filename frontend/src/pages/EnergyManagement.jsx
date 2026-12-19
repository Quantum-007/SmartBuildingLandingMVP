import { Link } from 'react-router-dom'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Zap, Battery, Sun, Leaf, ArrowRight, Home } from 'lucide-react'
import MarylandNeighborhoodPower from '../components/MarylandNeighborhoodPower'
import { computeMicrogridState } from '../lib/marylandMicrogrid'

export default function EnergyManagement({ buildings, selectedBuilding }) {
  const snapshot = computeMicrogridState({ hour: 14, exportPriority: 62, batterySoc: 81 })

  return (
    <div className="space-y-6" data-testid="energy-management">
      <div className="flex flex-col lg:flex-row lg:items-end lg:justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold">Energy Management</h2>
          <p className="text-muted-foreground">
            Monitor campus consumption, solar production, battery storage, and surplus power shared with the surrounding Maryland neighborhood
            {selectedBuilding?.name ? ` · ${selectedBuilding.name}` : ''}
            {buildings?.length ? ` · ${buildings.length} buildings` : ''}
          </p>
        </div>
        <Link
          to="/neighborhood"
          className="inline-flex items-center gap-2 rounded-lg bg-gray-900 text-white px-4 py-2 text-sm font-medium hover:bg-gray-800"
        >
          Open Maryland microgrid
          <ArrowRight className="w-4 h-4" />
        </Link>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Consumption</CardTitle>
            <Zap className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{snapshot.buildingLoadKw} kW</div>
            <p className="text-xs text-muted-foreground">
              Current Bethesda campus load
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Solar Production</CardTitle>
            <Sun className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{snapshot.solarKw} kW</div>
            <p className="text-xs text-muted-foreground">
              Live campus generation
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Battery Status</CardTitle>
            <Battery className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{snapshot.batterySoc}%</div>
            <p className="text-xs text-muted-foreground">
              Charge level · {snapshot.batteryCapacityKwh} kWh
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Neighborhood Export</CardTitle>
            <Home className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{snapshot.neighborhoodExportKw} kW</div>
            <p className="text-xs text-muted-foreground">
              {snapshot.homesPowered} Maryland homes supported
            </p>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Maryland Neighborhood Power</CardTitle>
          <CardDescription>
            Interactive microgrid controls for export priority, Pepco peak demand, and islanded backup during a Maryland outage.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <MarylandNeighborhoodPower embedded />
        </CardContent>
      </Card>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Leaf className="h-4 w-4" />
              Estimated utility savings
            </CardTitle>
            <CardDescription>Pepco bill reduction from self-consumption and neighborhood sharing</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold">${snapshot.todaySavingsUsd.toLocaleString()}</div>
            <p className="text-sm text-muted-foreground mt-2">
              Projected ${snapshot.monthlySavingsUsd.toLocaleString()} this month, including community export credits.
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Grid resilience</CardTitle>
            <CardDescription>Backup posture for the campus and surrounding Bethesda homes</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold">{snapshot.resilienceHours} hrs</div>
            <p className="text-sm text-muted-foreground mt-2">{snapshot.gridStatus} · {snapshot.resilienceLabel}</p>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
