// Typed with the DTO, so a DTO change breaks this file at build time.
import type { CreateThingRequest, CreateThingOk } from '../dto/thing/CreateThing'

export function mockCreateThing(data: CreateThingRequest): CreateThingOk {
  return { id: 'mock-1', name: data.name }
}
