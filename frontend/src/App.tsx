import { Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import NewCase from './pages/NewCase'
import CaseList from './pages/CaseList'
import CaseDetail from './pages/CaseDetail'
import ResponsibleAILog from './pages/ResponsibleAILog'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/cases" element={<CaseList />} />
        <Route path="/cases/new" element={<NewCase />} />
        <Route path="/cases/:id" element={<CaseDetail />} />
        <Route path="/responsible-ai-log" element={<ResponsibleAILog />} />
      </Route>
    </Routes>
  )
}
