/** Warns that the answer leaves out closures that the route network does not know. */
export const IgnoredClosures = ({ places }: { places: string[] }) => {
  if (places.length === 0) return null

  return (
    <p role="alert" className="text-[#d29922]">
      Not taken into account: {places.join(', ')}. I can only close the passages listed in the Route Planner, so a
      route shown here may cross a place that you called closed.
    </p>
  )
}
