// Shared once at the dto root. Never redefine these in an endpoint file.
export interface MessageResponse {
  detail: string
}

export interface ErrorResponse {
  detail: string
  code?: string
}
