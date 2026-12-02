// Mirrors backend dto/thing/CreateThing: request AND response of ONE endpoint in ONE file.
import type { MessageResponse, ErrorResponse } from '../Common'

export interface CreateThingRequest {
  name: string
}

export interface CreateThingOk {
  id: string
  name: string
}

// Every endpoint response is a union with the two shared responses.
export type CreateThingResponse = CreateThingOk | MessageResponse | ErrorResponse
