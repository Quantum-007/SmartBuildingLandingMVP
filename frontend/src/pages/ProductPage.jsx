import { Link } from 'react-router-dom'
import { ArrowRight, Battery, Gauge, Shield, Sun, Timer, Zap } from 'lucide-react'
import SiteHeader from '../components/SiteHeader'
import ArchitectureDiagram from '../components/ArchitectureDiagram'
import RoiCalculator from '../components/RoiCalculator'
import { Button } from '@/components/ui/button'

const BENCHMARKS = [
  {
    id: 'cost-savings',
    label: 'MPC cost savings',
    value: '89.05%',
    detail: '$86.05 vs $786.06 naive on the Pepco summer heatwave day',
    icon: Zap,
  },
  {
    id: 'island-survival',
    label: 'Island survival',
    value: '24 h vs 2.25 h',
    detail: 'MPC keeps the campus and neighborhood up for a full design day',
    icon: Battery,
  },
  {
    id: 'solve-time',
    label: 'HiGHS solve time',
    value: '22.9 ms',
    detail: '15-minute receding-horizon dispatch stays inside the control loop',
    icon: Timer,
  },
  {
    id: 'voltage',
    label: 'Feeder voltage',
    value: '0.973–1.000 pu',
    detail: 'DistFlow across 40 Maryland neighborhood nodes, ANSI C84.1 Range A',
    icon: Gauge,
  },
  {
    id: 'saidi',
    label: 'Resilience',
    value: 'SAIDI −62.2%',
    detail: 'Monte Carlo feeder study also reports SAIFI −46.6% versus baseline',
    icon: Shield,
  },
]

export default function ProductPage() {
  return (
    <div className="min-h-screen bg-white" data-testid="product-page">
      <SiteHeader />

      <section className="px-6 py-16 bg-gray-50 border-b border-gray-100">
        <div className="max-w-5xl mx-auto text-center">
          <p className="text-sm font-medium text-gray-500 mb-3">Flagship product</p>
          <h1 className="text-4xl md:text-5xl font-bold text-gray-900 leading-tight">
            Quantum Smart Building
            <span className="block text-gray-600 mt-2">Maryland Neighborhood Power</span>
          </h1>
          <p className="text-lg text-gray-600 mt-6 max-w-3xl mx-auto leading-relaxed">
            One campus microgrid that cuts Pepco-class operating cost, holds ANSI voltage across surrounding homes,
            and keeps critical Maryland load islanded when the utility feeder drops.
          </p>
          <div className="flex flex-col sm:flex-row gap-3 justify-center mt-8">
            <Button asChild className="bg-gray-900 hover:bg-gray-800 text-white">
              <a href="#roi-calculator">
                Size a Maryland microgrid
                <ArrowRight className="w-4 h-4 ml-2" />
              </a>
            </Button>
            <Button asChild variant="outline">
              <Link to="/docs">Open technical docs</Link>
            </Button>
          </div>
        </div>
      </section>

      <section className="px-6 py-16">
        <div className="max-w-7xl mx-auto">
          <div className="max-w-3xl mb-10">
            <h2 className="text-3xl font-bold text-gray-900">Verified design-day benchmarks</h2>
            <p className="text-gray-600 mt-3">
              Measured on the Maryland summer heatwave study and served live by GET /api/v1/mpc/benchmark and GET /api/v1/feeder/resilience.
            </p>
          </div>
          <div className="grid md:grid-cols-2 xl:grid-cols-5 gap-4" data-testid="benchmark-cards">
            {BENCHMARKS.map((card) => {
              const Icon = card.icon
              return (
                <article key={card.id} className="rounded-2xl border border-gray-200 p-5 bg-white" data-testid={`benchmark-${card.id}`}>
                  <Icon className="w-5 h-5 text-gray-700 mb-4" />
                  <p className="text-sm text-gray-500">{card.label}</p>
                  <p className="text-2xl font-bold text-gray-900 mt-1">{card.value}</p>
                  <p className="text-sm text-gray-600 mt-3 leading-relaxed">{card.detail}</p>
                </article>
              )
            })}
          </div>
        </div>
      </section>

      <section className="px-6 py-16 bg-gray-50 border-y border-gray-100">
        <div className="max-w-7xl mx-auto">
          <div className="flex items-center gap-3 mb-6">
            <Sun className="w-6 h-6 text-amber-600" />
            <h2 className="text-3xl font-bold text-gray-900">System architecture</h2>
          </div>
          <ArchitectureDiagram />
        </div>
      </section>

      <section id="roi-calculator" className="px-6 py-16">
        <div className="max-w-7xl mx-auto">
          <RoiCalculator />
        </div>
      </section>
    </div>
  )
}
