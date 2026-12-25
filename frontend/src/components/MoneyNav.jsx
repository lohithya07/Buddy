import { NavLink } from 'react-router-dom'

const LINKS = [
  { to: '/insights', label: 'Insights' },
  { to: '/reflection', label: 'Reflection' },
  { to: '/whatif', label: 'What-If' },
  { to: '/plan', label: 'Plan' },
  { to: '/goals', label: 'Goals' },
]

/** Phone-only sub-navigation for the five Money Mirror screens. */
export default function MoneyNav() {
  return (
    <nav className="money-nav" aria-label="Money Mirror sections">
      {LINKS.map(({ to, label }) => (
        <NavLink key={to} to={to} className={({ isActive }) => (isActive ? 'active' : '')}>
          {label}
        </NavLink>
      ))}
    </nav>
  )
}
