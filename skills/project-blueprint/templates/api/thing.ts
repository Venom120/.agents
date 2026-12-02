// Example api function for one domain. Copy per endpoint group.
import { api, withMock } from './http_client'
import type { CreateThingRequest, CreateThingResponse } from '../dto/thing/CreateThing'
import { mockCreateThing } from '../mock/thing'

// POST /api/things
export async function createThing(data: CreateThingRequest): Promise<CreateThingResponse> {
  return withMock(
    async () => (await api.post<CreateThingResponse>('/api/things', data)).data,
    () => mockCreateThing(data),
  )
}
