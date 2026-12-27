import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { shipmentService } from '@/services/shipmentService'
import type { AlertReviewRequest, DeliveryNeeds, RerouteRequest, ShipmentList, ShipmentRequest } from '@/entities/types'

const SHIPMENTS_KEY = ['shipments']

const countOpenAlerts = ({ shipments }: ShipmentList) =>
  shipments.flatMap((shipment) => shipment.alerts).filter((alert) => alert.review === null).length

const shipmentsQuery = {
  queryKey: SHIPMENTS_KEY,
  queryFn: () => shipmentService.list(),
  refetchInterval: 60 * 1000,
}

export const useShipments = () => useQuery(shipmentsQuery)

/** Number of alerts that nobody has reviewed yet. Shown on every page. */
export const useOpenAlertCount = () => useQuery({ ...shipmentsQuery, select: countOpenAlerts }).data ?? 0

const useShipmentMutation = <Variables, Result>(mutationFn: (variables: Variables) => Promise<Result>) => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn,
    // Also after a refusal: the shipment on the screen may be outdated.
    onSettled: () => queryClient.invalidateQueries({ queryKey: SHIPMENTS_KEY }),
  })
}

export const useTrackShipment = () =>
  useShipmentMutation((request: ShipmentRequest) => shipmentService.track(request))

export const useReviewAlert = (id: string) =>
  useShipmentMutation((request: AlertReviewRequest) => shipmentService.reviewAlert(id, request))

export const useReroute = (id: string) =>
  useShipmentMutation((request: RerouteRequest) => shipmentService.reroute(id, request))

export const useChangeNeeds = (id: string) =>
  useShipmentMutation((needs: Partial<DeliveryNeeds>) => shipmentService.changeNeeds(id, needs))

export const useCloseShipment = () => useShipmentMutation((id: string) => shipmentService.close(id))

export const useRerouteOptions = (id: string) => {
  return useMutation({
    mutationFn: (closedPassages: string[]) => shipmentService.getRerouteOptions(id, closedPassages),
  })
}
