import { isAxiosError } from 'axios'
import apiClient from './apiClient'
import type {
  AlertReviewRequest,
  DeliveryNeeds,
  RerouteOptions,
  RerouteRequest,
  Shipment,
  ShipmentList,
  ShipmentRequest,
} from '@/entities/types'

export const shipmentService = {
  async list(): Promise<ShipmentList> {
    const response = await apiClient.get<ShipmentList>('/shipments')
    return response.data
  },

  async track(request: ShipmentRequest): Promise<Shipment> {
    const response = await apiClient.post<Shipment>('/shipments', request)
    return response.data
  },

  async reviewAlert(id: string, request: AlertReviewRequest): Promise<Shipment> {
    const response = await apiClient.post<Shipment>(`/shipments/${id}/reviews`, request)
    return response.data
  },

  async getRerouteOptions(id: string, closedPassages: string[]): Promise<RerouteOptions> {
    const response = await apiClient.post<RerouteOptions>(`/shipments/${id}/reroute-options`, {
      closed_passages: closedPassages,
    })
    return response.data
  },

  async reroute(id: string, request: RerouteRequest): Promise<Shipment> {
    const response = await apiClient.post<Shipment>(`/shipments/${id}/reroute`, request)
    return response.data
  },

  /** A date that is left out stays as it is. */
  async changeNeeds(id: string, needs: Partial<DeliveryNeeds>): Promise<Shipment> {
    const response = await apiClient.post<Shipment>(`/shipments/${id}/needs`, needs)
    return response.data
  },

  async close(id: string): Promise<void> {
    await apiClient.post(`/shipments/${id}/close`)
  },
}

/** The reason that the server gives for refusing a request, or the fallback. */
export const getRefusal = (error: unknown, fallback: string) => {
  const detail: unknown = isAxiosError(error) ? error.response?.data?.detail : undefined
  return typeof detail === 'string' ? detail : fallback
}
