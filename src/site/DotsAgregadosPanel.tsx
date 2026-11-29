import { useEffect, useState } from "react";

type Point = [number, number];
type Data = Record<string, any>;

const nf = (value: unknown, digits = 3) =>
  value == null || !Number.isFinite(Number(value))
    ? "—"
    : Number(value).toLocaleString("es-AR", { minimumFractionDigits: digits, maximumFractionDigits: digits });

export function DotsAgregadosPanel({ vertices }: { vertices: Point[] }) {
  const [result, setResult] = useState<Data | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const lotKey = JSON.stringify(vertices);

  useEffect(() => {
    setResult(null);
    setError("");
  }, [lotKey]);

  const analyze = async () => {
    setBusy(true);
    setError("");
    try {
      const response = await fetch("/api/dots/serie-sentinel", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ polygon: vertices, days: 365, scenes: 10 }),
        signal: AbortSignal.timeout(58000),
      });
      const json = await response.json();
      if (!response.ok || json.status !== "recibido") {
        throw new Error(json.error || "No se pudo completar el análisis.");
      }
      setResult(json);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Sentinel-2 no respondió. Probá de nuevo.");
    } finally {
      setBusy(false);
    }
  };

  const summary = result?.analysis?.summary;
  const observations = result?.analysis?.observations || [];

  return (
    <section className="dots-agregados-panel">
      <h4>DOTS · Evolución, anomalías y velocidad NDVI</h4>
      <p className="footnote">
        Analiza escenas reales de Sentinel-2 ya filtradas por la máscara SCL. Las anomalías son señales
        para revisar el lote; no identifican por sí solas la causa agronómica.
      </p>
      {!result && (
        <button onClick={() => void analyze()} disabled={busy || vertices.length < 3}>
          {busy ? "Analizando escenas Sentinel-2…" : "Analizar evolución del lote"}
        </button>
      )}
      {error && <p className="error">{error}</p>}
      {summary && (
        <>
          <div className="zone-rows">
            <div className="zone-row">
              <span><b>Último NDVI</b><small>{summary.last_date}</small></span>
              <strong>{nf(summary.latest_ndvi)}</strong>
            </div>
            <div className="zone-row">
              <span><b>Tendencia</b><small>NDVI por día · regresión lineal</small></span>
              <strong>{nf(summary.trend_ndvi_per_day, 6)}</strong>
            </div>
            <div className="zone-row">
              <span><b>Velocidad reciente</b><small>Entre las dos últimas observaciones</small></span>
              <strong>{nf(summary.latest_velocity_ndvi_per_day, 6)}</strong>
            </div>
            <div className="zone-row">
              <span><b>Anomalía robusta</b><small>{summary.historical_baseline_available ? "Desvío respecto de la mediana" : "Faltan observaciones para una línea de base"}</small></span>
              <strong>{summary.latest_robust_anomaly_score == null ? "—" : nf(summary.latest_robust_anomaly_score, 2)}</strong>
            </div>
            <div className="zone-row">
              <span><b>Observaciones válidas</b><small>{summary.first_date} a {summary.last_date}</small></span>
              <strong>{summary.valid_after_outlier_screen} / {summary.n}</strong>
            </div>
            <div className="zone-row">
              <span><b>Estacionalidad</b><small>Meses húmedos y secos configurados</small></span>
              <strong>{summary.dry_minus_wet == null ? "—" : nf(summary.dry_minus_wet)}</strong>
            </div>
          </div>
          <p className="footnote">
            Lectura: {summary.variation_label}. Los valores atípicos se marcan, pero no se borran del historial.
            La comparación estacional debe ajustarse a la región y al cultivo.
          </p>
          <div className="zone-rows">
            {observations.map((row: Data) => (
              <div className="zone-row" key={row.date}>
                <span><b>{row.date}</b><small>{row.outlier ? "Observación atípica · revisar calidad" : "Observación válida"}</small></span>
                <span>NDVI {nf(row.ndvi)}</span>
                <span>Δ/día {nf(row.velocity_ndvi_per_day, 5)}</span>
              </div>
            ))}
          </div>
          <button onClick={() => void analyze()} disabled={busy}>
            {busy ? "Actualizando…" : "Actualizar análisis"}
          </button>
        </>
      )}
    </section>
  );
}
