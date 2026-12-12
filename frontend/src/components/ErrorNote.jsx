export default function ErrorNote({ error }) {
  if (!error) return null
  return (
    <div className="mb-4 rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
      {error} The page is not showing any made-up values in the meantime.
    </div>
  )
}
