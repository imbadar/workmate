import { Navigate, Route, Routes } from 'react-router-dom'
import { homePath, useAuth } from './context/AuthContext'
import Layout from './components/Layout'
import ProtectedRoute from './components/ProtectedRoute'
import Spinner from './components/Spinner'
import Login from './pages/Login'
import Register from './pages/Register'
import ClientDashboard from './pages/client/ClientDashboard'
import ProjectList from './pages/client/ProjectList'
import NewProject from './pages/client/NewProject'
import ProjectDetail from './pages/client/ProjectDetail'
import BrowseProjects from './pages/freelancer/BrowseProjects'
import ProjectView from './pages/freelancer/ProjectView'
import MyProposals from './pages/freelancer/MyProposals'
import MyWork from './pages/freelancer/MyWork'
import WorkDetail from './pages/freelancer/WorkDetail'
import ReviewerCase from './pages/reviewer/ReviewerCase'
import Wallet from './pages/shared/Wallet'
import DisputeList from './pages/shared/DisputeList'
import DisputeCase from './pages/shared/DisputeCase'
import FreelancerDashboard from './pages/freelancer/FreelancerDashboard'
import ReviewerDashboard from './pages/reviewer/ReviewerDashboard'

function Home() {
  const { user, loading } = useAuth()
  if (loading) return <Spinner />
  return <Navigate to={user ? homePath(user.role) : '/login'} replace />
}

// One workspace per role. ProtectedRoute keeps each role out of the others.
const workspace = (role, Dashboard, pages = null) => (
  <Route path={`/${role}`} element={<ProtectedRoute role={role}><Layout /></ProtectedRoute>}>
    <Route index element={<Dashboard />} />
    {pages}
  </Route>
)

const clientPages = (
  <>
    <Route path="projects" element={<ProjectList />} />
    <Route path="projects/new" element={<NewProject />} />
    <Route path="projects/:projectId" element={<ProjectDetail />} />
    <Route path="wallet" element={<Wallet />} />
    <Route path="disputes" element={<DisputeList />} />
    <Route path="disputes/:disputeId" element={<DisputeCase />} />
  </>
)

const freelancerPages = (
  <>
    <Route path="browse" element={<BrowseProjects />} />
    <Route path="browse/:projectId" element={<ProjectView />} />
    <Route path="proposals" element={<MyProposals />} />
    <Route path="work" element={<MyWork />} />
    <Route path="work/:projectId" element={<WorkDetail />} />
    <Route path="wallet" element={<Wallet />} />
    <Route path="disputes" element={<DisputeList />} />
    <Route path="disputes/:disputeId" element={<DisputeCase />} />
  </>
)

const reviewerPages = (
  <>
    <Route path="disputes" element={<DisputeList />} />
    <Route path="disputes/:disputeId" element={<ReviewerCase />} />
  </>
)

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      {workspace('client', ClientDashboard, clientPages)}
      {workspace('freelancer', FreelancerDashboard, freelancerPages)}
      {workspace('reviewer', ReviewerDashboard, reviewerPages)}
      <Route path="*" element={<div className="center"><h1>Page not found</h1><a href="/">Go to my workspace</a></div>} />
    </Routes>
  )
}
