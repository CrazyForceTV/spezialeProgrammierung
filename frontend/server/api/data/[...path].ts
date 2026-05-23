// Server-side Proxy zum Data Service. Browser ruft /api/data/<...> auf —
// dieser Handler leitet auf http://data-service:8000/<...> weiter. Damit muss
// der Data Service weder im Cluster noch in Docker Compose extern exponiert
// werden (BFF-Pattern, Sicherheit).
export default defineEventHandler(async (event) => {
  const config = useRuntimeConfig();
  const path = (getRouterParam(event, "path") ?? "").replace(/^\/+/, "");
  const query = getQuery(event);
  const qs = new URLSearchParams(
    Object.entries(query).flatMap(([k, v]) =>
      Array.isArray(v) ? v.map((vv) => [k, String(vv)] as [string, string])
                       : [[k, String(v)] as [string, string]],
    ),
  ).toString();
  const target = `${config.dataServiceUrl}/${path}${qs ? `?${qs}` : ""}`;
  return await proxyRequest(event, target);
});
