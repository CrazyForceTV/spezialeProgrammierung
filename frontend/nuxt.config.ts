// Nuxt 3 Konfiguration. Die Service-URLs sind zur Laufzeit ueber Env-Variablen
// konfigurierbar (Docker Compose / Kubernetes), mit Defaults fuer lokale Nutzung.
export default defineNuxtConfig({
  ssr: false,
  compatibilityDate: "2025-01-01",
  runtimeConfig: {
    // Server-only: interne Cluster-URLs fuer den BFF-Proxy (server/api/...).
    // Browser sieht diese Werte nicht.
    dataServiceUrl: process.env.NUXT_DATA_SERVICE_URL || "http://localhost:8000",
    aiServiceUrl: process.env.NUXT_AI_SERVICE_URL || "http://localhost:8001",
    public: {
      // Browser ruft die APIs ueber denselben Origin auf; das Frontend proxied
      // intern an data-service/ai-service. Defaults passen zur BFF-Route.
      dataApi: process.env.NUXT_PUBLIC_DATA_API || "/api/data",
      aiApi: process.env.NUXT_PUBLIC_AI_API || "/api/ai",
    },
  },
});
