import { ApiError } from '@/lib/api-client'

interface ErrorMessageProps {
  error: unknown
}

/** Shows what went wrong, plus the request ID to quote when asking for help. */
export function ErrorMessage({ error }: ErrorMessageProps) {
  const message = error instanceof Error ? error.message : 'Something went wrong.'
  const requestId = error instanceof ApiError ? error.requestId : null
  return (
    <p role="alert" className="error">
      {message}
      {requestId && <span className="request-id"> (request ID: {requestId})</span>}
    </p>
  )
}
