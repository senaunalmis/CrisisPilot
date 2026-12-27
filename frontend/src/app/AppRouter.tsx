import { Routes, Route } from 'react-router-dom'
import { TopAppBar, SideNavBar } from '@/shared/layout'
import { Dashboard } from '@/pages/Dashboard'
import { Events } from '@/pages/Events'
import { IncidentReport } from '@/pages/IncidentReport'
import { AnalysisDetail } from '@/pages/AnalysisDetail'
import { SimulationDetail } from '@/pages/SimulationDetail'
import { RoutePlanner } from '@/pages/RoutePlanner'
import { Shipments } from '@/pages/Shipments'
import { ResponsePlan } from '@/pages/ResponsePlan'
import { DecisionLog } from '@/pages/DecisionLog'
import { Assistant } from '@/pages/Assistant'
import { IncompleteNotice } from '@/shared/ui'

export const AppRouter = () => {
  return (
    <div className="bg-surface-container-lowest text-on-surface h-screen w-screen overflow-hidden flex flex-col grid-bg font-body-sm text-body-sm">
      <TopAppBar />
      <div className="flex flex-1 overflow-hidden">
        <SideNavBar />
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/events" element={<Events />} />
          <Route path="/events/:id/report" element={<IncidentReport />} />
          <Route
            path="/analysis"
            element={
              <main className="flex-1 p-gutter overflow-y-auto">
                <IncompleteNotice missing="The Impact Analysis page is on the impactAnalysis branch. It still has to be merged and connected to real data." />
              </main>
            }
          />
          <Route path="/analysis/:id" element={<AnalysisDetail />} />
          <Route path="/simulation/:id" element={<SimulationDetail />} />
          <Route path="/routes" element={<RoutePlanner />} />
          <Route path="/shipments" element={<Shipments />} />
          <Route path="/assistant" element={<Assistant />} />
          <Route path="/response" element={<ResponsePlan />} />
          <Route path="/decisions" element={<DecisionLog />} />
        </Routes>
      </div>
    </div>
  )
}
