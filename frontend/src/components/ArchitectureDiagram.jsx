const LAYERS = [
  {
    title: 'React product surfaces',
    items: ['/product ROI showcase', '/docs API explorer', '/neighborhood control room'],
  },
  {
    title: 'Flask /api/v1',
    items: ['platform/roi', 'mpc/benchmark', 'feeder/solve', 'gateway/status', 'platform/step'],
  },
  {
    title: 'Engineering packages',
    items: ['mpc_optimizer · HiGHS', 'feeder_twin · DistFlow', 'protocol_gateway · HIL', 'telemetry_stream · SSE/WS'],
  },
  {
    title: 'Maryland field plane',
    items: ['Campus PV + BESS', '12.47 kV feeder', '40 neighborhood nodes', 'Pepco / BGE / Delmarva / PE / SMECO'],
  },
]

export default function ArchitectureDiagram() {
  return (
    <div className="rounded-2xl border border-gray-200 bg-white p-6" data-testid="architecture-diagram">
      <div className="grid gap-4 md:grid-cols-4">
        {LAYERS.map((layer, index) => (
          <div key={layer.title} className="relative">
            <div className="h-full rounded-xl border border-gray-200 bg-gray-50 p-4">
              <p className="text-xs uppercase tracking-wide text-gray-500 mb-2">Layer {index + 1}</p>
              <h3 className="font-semibold text-gray-900 mb-3">{layer.title}</h3>
              <ul className="space-y-2">
                {layer.items.map((item) => (
                  <li key={item} className="text-sm text-gray-600 bg-white rounded-lg border border-gray-100 px-3 py-2">
                    {item}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        ))}
      </div>
      <p className="text-sm text-gray-500 mt-4">
        Closed-loop path: HIL gateway telemetry → HiGHS MPC dispatch → DistFlow feeder limits → signed telemetry publish.
      </p>
    </div>
  )
}
