import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { money } from '../utils/format'

const NAV = {
  client: [['', 'Dashboard'], ['projects', 'My projects'], ['projects/new', 'New project'], ['wallet', 'Wallet'], ['disputes', 'Disputes']],
  freelancer: [['', 'Dashboard'], ['browse', 'Find work'], ['proposals', 'My proposals'], ['work', 'My work'], ['wallet', 'Wallet'], ['disputes', 'Disputes']],
  reviewer: [['', 'Dashboard'], ['disputes', 'Case queue']],
}

const ROLE_NAMES = { client: 'Client', freelancer: 'Freelancer', reviewer: 'Quality Reviewer' }

export default function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const hasWallet = user.role !== 'reviewer'

  return (
    <>
      <header className="navbar">
        <div className="navbar-inner">
          <span className="brand">Work<b>Mate</b></span>
          <nav>
            {NAV[user.role].map(([path, text]) => (
              <NavLink key={text} to={`/${user.role}/${path}`.replace(/\/$/, '')} end>{text}</NavLink>
            ))}
          </nav>
          <div className="navbar-right">
            {hasWallet && <span className="chip" title="Spendable balance">{money(user.walletBalance)}</span>}
            <span className="badge">{ROLE_NAMES[user.role]}</span>
            <span className="muted small">{user.fullName}</span>
            <button className="btn btn-ghost" onClick={() => { logout(); navigate('/login') }}>Log out</button>
          </div>
        </div>
      </header>
      <main className="container"><Outlet /></main>
    </>
  )
}
