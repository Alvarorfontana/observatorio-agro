// Guía de variables: las cinco principales, los mapas y las demás. Cada una lleva al lugar justo. La carta usa la misma lista (recomendaciones.py).
import React, { useEffect, useState } from "react";

type Entrada = [pregunta: string, vas_a_ver: string, destino: string];
const CINCO: Entrada[] = [
  ["Cómo está el río", "Altura de hoy en tu ciudad, si sube o baja y cuánto falta para la alerta", "#mi-ciudad"],
  ["Cuánto demora el agua", "Los días que tarda la crecida de una ciudad a otra", "#cuanto-tarda"],
  ["Cuánto llueve en el norte", "Brasil, afluentes del Iguazú, Paraguay y Bolivia, a 15 días", "#lluvia-arriba"],
  ["Cuánto llueve en la zona", "Los próximos 5 días en tu ciudad", "#lluvia-zona"],
  ["Cómo viene El Niño", "Mapa del mar y qué lluvia suele traer", "#el-nino"],
];
const GRUPOS: [string, Entrada[]][] = [
  ["Los mapas", [
    ["El mapa de la crecida", "Río, demora, lluvia en el norte y lluvia en la zona, en un solo mapa", "#mapa"],
    ["Cómo baja el agua del norte", "Animado, ciudad por ciudad (en Diario Federal)", "https://www.diariofederal.com.ar/datos/inundaciones/#crecida"],
    ["Antes y después, desde el satélite", "Corrés la barra y comparás (en Diario Federal)", "https://www.diariofederal.com.ar/datos/inundaciones/#comparador"],
    ["Agua donde no tiene que haber", "Mapa de radar de ocho zonas de Corrientes", "/anegamientos"],
    ["La zona baja de mi ciudad", "Mapa del terreno a pocos metros del río. No cuenta las defensas", "/poblacion#crecidas"],
    ["Hacé tu propio mapa de radar", "Marcás tu zona y comparás el agua entre dos fechas", "/radar"],
  ]],
  ["Otras variables", [
    ["Fechas de llegada", "Qué ciudades recibirían agua y cuándo", "#viene-agua"],
    ["Represas de Brasil", "Cuánta agua sueltan Itaipú y otras", "#represas"],
    ["Tormentas, viento y calor", "Los próximos 5 días", "#tormentas"],
    ["Incendios, rayos y heladas", "Mapa de focos de calor y última noche", "/focos"],
    ["Barrios populares", "Mapa por ciudad, con familias y servicios", "/poblacion#barrios"],
    ["Dengue y olas de calor", "Condiciones del clima en 80 ciudades", "/poblacion#salud"],
    ["Mi campo", "Dibujás el lote en el mapa: agua, pasto, suelo y relieve", "/observatorio"],
    ["Qué hacer según el nivel", "Normal, atención, alerta y evacuación", "#que-hacer"],
  ]],
];

const FUENTES: [string, string][] = [
  ["Ríos", "Alturas medidas por la Prefectura Naval y pronóstico oficial del INA. Represas: operador eléctrico de Brasil (ONS)."],
  ["Satélites europeos", "Sentinel-1, un radar que ve el agua de noche y a través de las nubes, y Sentinel-2, que saca fotos del terreno."],
  ["Satélites de la NASA y la NOAA", "MODIS y VIIRS (agua e incendios), GPM (lluvia), SMAP (humedad del suelo), Landsat (con el USGS) y GOES-19 (rayos y heladas)."],
  ["El Niño", "Temperatura del mar, boyas del Pacífico y pronósticos de la NOAA, y pronóstico de la Universidad de Columbia."],
  ["Lluvia y tiempo", "Modelos del centro europeo ECMWF y del estadounidense GFS. Caudales: modelo europeo GloFAS."],
  ["Población", "WorldPop y el Registro Nacional de Barrios Populares (RENABAP)."],
];

const ir = (id: string) => document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });

export function GuiaVariables({ listo }: { listo: boolean }) {
  const [lejos, setLejos] = useState(false);
  // Quien llega con un enlace (/alertas#mapa) baja solo cuando ya están los datos
  useEffect(() => {
    const id = location.hash.slice(1);
    if (!listo || !id) return;
    const t = setTimeout(() => ir(id), 300);
    return () => clearTimeout(t);
  }, [listo]);
  useEffect(() => {
    const f = () => setLejos(scrollY > 1600);
    addEventListener("scroll", f, { passive: true });
    return () => removeEventListener("scroll", f);
  }, []);
  const item = ([q, d, to]: Entrada) => <a href={to} aria-disabled={to[0] === "#" && !listo ? true : undefined}
    onClick={e => { if (to[0] !== "#") return; e.preventDefault(); history.replaceState({}, "", to); if (listo) ir(to.slice(1)); }}><b>{q}</b><span>{d}</span></a>;
  return <div className="gv" id="guia">
    <h3>Las cinco variables para saber qué hacer</h3>
    <p>Tocá una y te lleva al lugar.{!listo && " Los datos tardan unos segundos en cargar."}</p>
    <ol className="gv-cinco">{CINCO.map(x => <li key={x[0]}>{item(x)}</li>)}</ol>
    {GRUPOS.map(([g, xs]) => <section key={g}><h4>{g}</h4><ul>{xs.map(x => <li key={x[0]}>{item(x)}</li>)}</ul></section>)}
    <details><summary>Qué es DOTS y de dónde saca la información</summary>
      <p>DOTS es un observatorio argentino que junta datos públicos de satélites, ríos y clima, y los explica en forma simple. No tiene satélites ni escalas propias: toma lo que publican estos organismos y dice de dónde sale cada dato. Es un servicio gratuito a la comunidad, junto con Diario Federal.</p>
      <dl>{FUENTES.map(([t, d]) => <div key={t}><dt>{t}</dt><dd>{d}</dd></div>)}</dl>
      <p>No reemplaza al INA, la Prefectura, los servicios meteorológicos ni Defensa Civil, que es quien ordena una evacuación.</p></details>
    {lejos && <button className="gv-volver" onClick={() => ir("guia")}>↑ Volver a la guía</button>}
  </div>;
}
