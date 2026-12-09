import { Link } from 'react-router'

export function NotFoundPage() {
  return (
    <section className="card stack">
      <h2>Page not found</h2>
      <Link to="/">Start a new bill</Link>
    </section>
  )
}
