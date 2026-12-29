"""
Generador de datos SINTETICOS: empresa de transporte de carga pesada.
Flota de 30 camiones de 30 t, rutas desde/hacia Uchiza, clientes del rubro palmero
(aceite, envases, fertilizantes, cartones, jabones), factoring y pagos semanales (jueves).

Todos los datos son simulados. Los nombres de clientes son genericos.
Semilla fija -> resultados reproducibles.
Requisitos: pandas, numpy
"""
import os
import math
import numpy as np
import pandas as pd

SEED = 2027
rng = np.random.default_rng(SEED)
OUT = os.path.dirname(os.path.abspath(__file__))

INICIO = pd.Timestamp("2025-07-01")
FIN = pd.Timestamp("2026-09-30")          # fecha de corte
N_CAMIONES = 30
CAPACIDAD_T = 30
CAMION_COMBUSTIBLE = 22                   # historia: rinde peor desde feb-2026
CAMION_TALLER = 17                        # historia: muchas averias
INICIO_ANOMALIA = pd.Timestamp("2026-02-01")
IGV = 0.18

# ---------------------------------------------------------------- distancias (km, aproximadas)
_d = {("Lima", "Uchiza"): 960, ("Lima", "Pucallpa"): 790, ("Uchiza", "Pucallpa"): 510,
      ("Uchiza", "Chanchamayo"): 640, ("Uchiza", "Huanuco"): 330, ("Lima", "Chanchamayo"): 300,
      ("Lima", "Huanuco"): 410, ("Pucallpa", "Chanchamayo"): 700, ("Pucallpa", "Huanuco"): 440,
      ("Chanchamayo", "Huanuco"): 330}


def dist(a, b):
    if a == b:
        return 0
    return _d.get((a, b), _d.get((b, a)))


# ---------------------------------------------------------------- dimensiones
RUTAS = [  # id, origen, destino, tarifa por tonelada (S/)
    (1, "Lima", "Uchiza", 240), (2, "Uchiza", "Lima", 228), (3, "Lima", "Pucallpa", 208),
    (4, "Uchiza", "Pucallpa", 168), (5, "Uchiza", "Chanchamayo", 196), (6, "Uchiza", "Huanuco", 100)]
dim_ruta = pd.DataFrame(RUTAS, columns=["id_ruta", "origen", "destino", "tarifa_ton"])
dim_ruta["km"] = [dist(o, d) for o, d in zip(dim_ruta.origen, dim_ruta.destino)]
dim_ruta["ruta"] = dim_ruta.origen + " - " + dim_ruta.destino
dim_ruta = dim_ruta[["id_ruta", "ruta", "origen", "destino", "km", "tarifa_ton"]]
RUTA = dim_ruta.set_index("id_ruta").to_dict("index")

CLIENTES = [  # id, nombre, rubro, plazo, retraso medio, retraso sd, tasa factoring mensual, mult tarifa, espera descarga h
    (1, "Agroindustrial Palmera del Norte S.A.", "Aceite y derivados", 60, 3, 4, 0.012, 0.97, 10),
    (2, "Refineria de Aceites del Oriente S.A.", "Aceite envasado", 45, 5, 5, 0.014, 1.00, 30),
    (3, "Plantaciones Nueva Esperanza S.A.C.", "Fertilizantes", 60, 8, 6, 0.018, 1.00, 9),
    (4, "Envases Plasticos Selva S.A.C.", "Baldes y tapas", 60, 40, 12, 0.025, 1.03, 11),
    (5, "Cartonera y Empaques Lima S.A.", "Cartones", 45, 10, 6, 0.016, 1.02, 8),
    (6, "Jabones y Detergentes del Pacifico S.A.", "Jabones", 60, 6, 5, 0.017, 1.00, 10),
    (7, "Distribuidora Oleaginosa Central S.A.C.", "Aceite y jabones", 75, 12, 8, 0.015, 1.00, 12),
    (8, "Comercial Agroinsumos Tocache E.I.R.L.", "Insumos agricolas", 45, 4, 5, 0.019, 1.05, 9)]
dim_cliente = pd.DataFrame(CLIENTES, columns=["id_cliente", "cliente", "rubro", "plazo_pago_dias", "retraso_medio",
                                              "retraso_sd", "tasa_factoring_mensual", "mult_tarifa", "espera_h"])
CLI = dim_cliente.set_index("id_cliente").to_dict("index")
PRODUCTOS = {1: ["Aceite en baldes", "Aceite en botellas"], 2: ["Aceite refinado en botellas", "Manteca vegetal"],
             3: ["Fertilizantes"], 4: ["Baldes plasticos", "Tapas"], 5: ["Cartones"], 6: ["Jabones"],
             7: ["Aceite en botellas", "Jabones"], 8: ["Fertilizantes", "Insumos agricolas"]}
CLI_RUTA = {1: {2: .55, 4: .50, 5: .40, 6: .40}, 2: {2: .25, 4: .30, 5: .30, 6: .20},
            3: {1: .18, 3: .25}, 4: {1: .30, 3: .25}, 5: {1: .20, 3: .25}, 6: {1: .14, 2: .08, 3: .25},
            7: {2: .12, 4: .20, 5: .30, 6: .20}, 8: {1: .18, 6: .20}}
RUTA_CLI = {}
for c, rr in CLI_RUTA.items():
    for r, w in rr.items():
        RUTA_CLI.setdefault(r, {})[c] = w

# camiones
marcas = [("Volvo", "FH 460"), ("Scania", "R450"), ("Freightliner", "Cascadia"), ("Kenworth", "T800"),
          ("Mercedes-Benz", "Actros 2645"), ("Volvo", "FH 540")]
camiones = []
for i in range(1, N_CAMIONES + 1):
    marca, modelo = marcas[(i - 1) % len(marcas)]
    anio = int(rng.integers(2016, 2025))
    placa = "".join(rng.choice(list("ABCDEFGHJKLMNPRSTUVWXYZ"), 3)) + "-" + str(int(rng.integers(100, 999)))
    camiones.append((i, placa, marca, modelo, anio, CAPACIDAD_T, "Propio" if i % 3 == 0 else "Leasing"))
dim_camion = pd.DataFrame(camiones, columns=["id_camion", "placa", "marca", "modelo", "anio", "capacidad_t", "propiedad"])
KMG = {r.id_camion: float(np.clip(8.0 - 0.10 * (2026 - r.anio) + rng.normal(0, 0.25), 6.6, 8.4))
       for r in dim_camion.itertuples()}

nombres = ["Carlos", "Luis", "Jorge", "Pedro", "Juan", "Victor", "Hugo", "Raul", "Cesar", "Walter", "Edgar", "Oscar",
           "Manuel", "Ricardo", "Julio", "Angel", "Wilmer", "Elmer", "Segundo", "Percy", "Nilo", "Fidel"]
apellidos = ["Quispe", "Huaman", "Flores", "Rojas", "Mendoza", "Chavez", "Vargas", "Torres", "Salazar", "Paredes",
             "Condori", "Ramos", "Castillo", "Soto", "Cruz", "Rivera", "Ortiz", "Pacheco", "Medina", "Zevallos"]
conductores = []
usados = set()
for i in range(1, 37):
    while True:
        n = f"{rng.choice(nombres)} {rng.choice(apellidos)} {rng.choice(apellidos)}"
        if n not in usados:
            usados.add(n)
            break
    conductores.append((i, n, f"2{int(rng.integers(0, 3))}-0{int(rng.integers(1, 9))}-{int(rng.integers(2010, 2024))}"))
dim_conductor = pd.DataFrame(conductores, columns=["id_conductor", "conductor", "fecha_ingreso_txt"])
dim_conductor["fecha_ingreso"] = pd.to_datetime(
    [f"{2010 + int(rng.integers(0, 14))}-{int(rng.integers(1, 13)):02d}-01" for _ in range(36)])
dim_conductor = dim_conductor[["id_conductor", "conductor", "fecha_ingreso"]]
DRV = {i: i for i in range(1, N_CAMIONES + 1)}  # conductor titular por camion

MES_FACTOR = {1: .85, 2: .85, 3: 1.0, 4: 1.1, 5: 1.1, 6: 1.05, 7: 1.0, 8: 1.0, 9: 1.05, 10: 1.1, 11: 1.1, 12: .95}


def p_ocioso(fecha):
    return float(np.clip(0.45 - 1.2 * (MES_FACTOR[fecha.month] - 0.85), 0.08, 0.5))


def precio_diesel(fecha):
    return 14.8 + 1.6 * (fecha - INICIO).days / (FIN - INICIO).days + rng.normal(0, 0.15)


def prox_jueves(fecha):
    return fecha + pd.Timedelta(days=((3 - fecha.weekday()) % 7) or 7)


# ---------------------------------------------------------------- simulacion por camion
viajes, mant, estados = [], [], {}


def marcar(tid, ini, ndias, estado, km=0.0):
    for k in range(int(ndias)):
        d = ini + pd.Timedelta(days=k)
        if d > FIN:
            break
        estados[(tid, d)] = (estado, round(km / max(int(ndias), 1), 1))


def sacar(dic):
    k = list(dic.keys())
    p = np.array(list(dic.values()), dtype=float)
    return k[int(rng.choice(len(k), p=p / p.sum()))]


for tid in range(1, N_CAMIONES + 1):
    t = INICIO + pd.Timedelta(days=int(rng.integers(0, 5)))
    loc = "Lima" if rng.random() < .5 else "Uchiza"
    km_prev, km_llanta = rng.uniform(0, 9000), rng.uniform(0, 40000)
    while t <= FIN:
        prog = (t - INICIO).days / (FIN - INICIO).days
        # --- taller
        if km_prev >= 10000:
            dias = int(rng.choice([1, 2, 3], p=[.3, .5, .2]))
            mant.append((tid, t, dias, "Preventivo", round(rng.normal(1800, 250), 2)))
            marcar(tid, t, dias, "Taller"); t += pd.Timedelta(days=dias); km_prev = 0
        if km_llanta >= 45000:
            mant.append((tid, t, 1, "Llantas", round(rng.uniform(6500, 9500), 2)))
            marcar(tid, t, 1, "Taller"); t += pd.Timedelta(days=1); km_llanta = 0
        if rng.random() < (0.16 if tid == CAMION_TALLER else 0.035):
            dias = min(2 + int(rng.gamma(2, 2)), 14)
            mult = (1 + 0.7 * prog) if tid == CAMION_TALLER else 1.0
            mant.append((tid, t, dias, "Correctivo", round(float(rng.lognormal(math.log(3200), .6)) * mult, 2)))
            marcar(tid, t, dias, "Taller"); t += pd.Timedelta(days=dias)
        # --- tiempo ocioso (sin carga asignada)
        if rng.random() < p_ocioso(t):
            dias = int(rng.integers(1, 4))
            marcar(tid, t, dias, "Parado"); t += pd.Timedelta(days=dias)
        if t > FIN:
            break
        # --- reposicion en vacio
        km_v = 0
        if loc not in ("Lima", "Uchiza"):
            opciones = {"Pucallpa": {"Uchiza": .55, "Lima": .45}, "Chanchamayo": {"Lima": .6, "Uchiza": .4},
                        "Huanuco": {"Uchiza": .7, "Lima": .3}}[loc]
            hub = sacar(opciones)
            km_v = dist(loc, hub)
            dias_rep = max(1, math.ceil(km_v / 520))
            marcar(tid, t, dias_rep, "En ruta vacio", km_v)
            t += pd.Timedelta(days=dias_rep); loc = hub
        else:
            hub = loc
        # --- ruta y cliente
        pesos = {"Lima": {1: .72, 3: .28}, "Uchiza": {2: .52, 4: .14, 5: .14, 6: .20}}[hub]
        id_ruta = sacar(pesos)
        id_cli = sacar(RUTA_CLI[id_ruta])
        ruta = RUTA[id_ruta]
        # --- carga
        h_carga = float(rng.exponential(6))
        marcar(tid, t, 1, "Carga/Descarga")
        extra = int(h_carga // 24)
        if extra:
            marcar(tid, t + pd.Timedelta(days=1), extra, "Espera")
        t_sal = t + pd.Timedelta(days=1 + extra)
        # --- transito
        km_c = ruta["km"]
        brk = 0.20 if id_ruta == 5 else 0.10
        retraso = int(rng.integers(1, 3)) if rng.random() < brk else 0
        dias_t = max(1, math.ceil(km_c / 500 * (1 + abs(rng.normal(0, .08))))) + retraso
        pactado = math.ceil(km_c / 500) + 1
        t_lle = t_sal + pd.Timedelta(days=dias_t)
        h_desc = float(rng.gamma(2, CLI[id_cli]["espera_h"] / 2))
        extra_d = int(h_desc // 24)
        t_cierre = t_lle + pd.Timedelta(days=1 + extra_d)
        if t_cierre > FIN:
            break
        marcar(tid, t_sal, dias_t, "En ruta cargado", km_c)
        marcar(tid, t_lle, 1, "Carga/Descarga")
        if extra_d:
            marcar(tid, t_lle + pd.Timedelta(days=1), extra_d, "Espera")
        # --- economia del viaje
        ton = float(np.clip(rng.normal(28.6, 1.4), 20, CAPACIDAD_T)) if id_ruta != 6 else float(np.clip(rng.normal(26, 3), 15, CAPACIDAD_T))
        ton = round(ton, 1)
        ingreso = round(ton * ruta["tarifa_ton"] * CLI[id_cli]["mult_tarifa"] * (1 + rng.normal(0, .015)), 2)
        kmg = KMG[tid] * (0.94 if id_ruta in (5, 6) else 1.0) * rng.normal(1, .03)
        if tid == CAMION_COMBUSTIBLE and t_sal >= INICIO_ANOMALIA:
            kmg *= 0.78
        galones = round(km_c / kmg + km_v / (kmg * 1.4), 1)
        pr = precio_diesel(t_sal)
        peajes = round(0.52 * (km_c + km_v) * rng.normal(1, .04), 2)
        dias_viaje = dias_t + 2 + (max(1, math.ceil(km_v / 520)) if km_v else 0)
        viaticos = round(70 * dias_viaje, 2)
        pago_cond = round(0.55 * (km_c + km_v), 2)
        cond = DRV[tid] if rng.random() > .12 else int(rng.integers(1, 37))
        viajes.append(dict(id_camion=tid, id_conductor=cond, id_cliente=id_cli, id_ruta=id_ruta,
                           producto=str(rng.choice(PRODUCTOS[id_cli])), fecha_salida=t_sal, fecha_llegada=t_lle,
                           fecha_cierre=t_cierre, toneladas=ton, km_cargado=km_c, km_vacio=km_v,
                           ingreso=ingreso, galones=galones, precio_galon=round(pr, 2), peajes=peajes,
                           viaticos=viaticos, pago_conductor=pago_cond, dias_transito=dias_t,
                           llegada_a_tiempo=int(dias_t <= pactado),
                           horas_espera_carga=round(h_carga, 1), horas_espera_descarga=round(h_desc, 1)))
        km_prev += km_c + km_v; km_llanta += km_c + km_v
        t = t_cierre; loc = ruta["destino"]

v = pd.DataFrame(viajes).sort_values(["fecha_salida", "id_camion"]).reset_index(drop=True)
v.insert(0, "id_viaje", range(1, len(v) + 1))
v["ocupacion_pct"] = (v.toneladas / CAPACIDAD_T * 100).round(1)

# ---------------------------------------------------------------- gastos por viaje (long)
g = []
for r in v.itertuples():
    for cat, monto, fecha, gal in [("Combustible", round(r.galones * r.precio_galon, 2), r.fecha_salida, r.galones),
                                   ("Peajes", r.peajes, r.fecha_salida, None),
                                   ("Viaticos", r.viaticos, r.fecha_salida, None),
                                   ("Pago conductor", r.pago_conductor, r.fecha_cierre, None)]:
        g.append((r.id_viaje, r.id_camion, cat, fecha, monto, gal, prox_jueves(fecha)))
fact_gastos = pd.DataFrame(g, columns=["id_viaje", "id_camion", "categoria", "fecha_gasto", "monto", "galones", "fecha_pago"])
fact_gastos.insert(0, "id_gasto", range(1, len(fact_gastos) + 1))

# ---------------------------------------------------------------- mantenimiento
m = pd.DataFrame(mant, columns=["id_camion", "fecha_ingreso", "dias_taller", "tipo", "costo"]).sort_values(
    ["fecha_ingreso", "id_camion"]).reset_index(drop=True)
m["fecha_salida"] = m.fecha_ingreso + pd.to_timedelta(m.dias_taller, unit="D")
m["fecha_pago"] = m.fecha_salida.apply(prox_jueves)
m.insert(0, "id_mantenimiento", range(1, len(m) + 1))
m = m[["id_mantenimiento", "id_camion", "fecha_ingreso", "fecha_salida", "tipo", "dias_taller", "costo", "fecha_pago"]]

# ---------------------------------------------------------------- costos fijos mensuales
cf = []
for mes in pd.date_range(INICIO.replace(day=1), FIN, freq="MS"):
    for c in dim_camion.itertuples():
        items = [("Seguro", 850), ("GPS", 110), ("SOAT y revision tecnica", 180), ("Administracion prorrateada", 500)]
        if c.propiedad == "Leasing":
            items.append(("Cuota leasing", 6500))
        for concepto, monto in items:
            cf.append((c.id_camion, mes, concepto, round(monto * rng.normal(1, .01), 2), mes + pd.Timedelta(days=9)))
fact_costos_fijos = pd.DataFrame(cf, columns=["id_camion", "mes", "concepto", "monto", "fecha_pago"])
fact_costos_fijos.insert(0, "id_costo_fijo", range(1, len(fact_costos_fijos) + 1))

# ---------------------------------------------------------------- facturas y factoring
v["sem_inicio"] = v.fecha_llegada.dt.to_period("W-SUN").dt.start_time
fac, v["id_factura"] = [], np.nan
nf = 0
for (cli, sem), grp in v.groupby(["id_cliente", "sem_inicio"]):
    emision = sem + pd.Timedelta(days=7)
    if emision > FIN:
        continue
    nf += 1
    c = CLI[cli]
    sub = round(grp.ingreso.sum(), 2); igv = round(sub * IGV, 2); total = round(sub + igv, 2)
    venc = emision + pd.Timedelta(days=int(c["plazo_pago_dias"]))
    f_adel = emision + pd.Timedelta(days=7 if rng.random() < .6 else 14)
    pago = venc + pd.Timedelta(days=int(round(rng.normal(c["retraso_medio"], c["retraso_sd"]))))
    if pago <= f_adel:
        pago = f_adel + pd.Timedelta(days=1)
    dias_fin = (pago - f_adel).days
    costo = round(total * (0.004 + c["tasa_factoring_mensual"] * dias_fin / 30), 2)
    pagada = pago <= FIN
    fac.append(dict(id_factura=nf, nro_factura=f"F001-{nf:06d}", id_cliente=cli, fecha_emision=emision,
                    fecha_vencimiento=venc, subtotal=sub, igv=igv, monto_total=total, fecha_adelanto=f_adel,
                    adelanto=round(total * 0.9, 2), fecha_pago_cliente=pago if pagada else pd.NaT,
                    dias_financiados=dias_fin if pagada else np.nan, costo_factoring=costo if pagada else np.nan,
                    estado="Cobrada" if pagada else "Pendiente"))
    v.loc[grp.index, "id_factura"] = nf
fact_facturas = pd.DataFrame(fac)
# adelanto solo si ya ocurrio
fact_facturas.loc[fact_facturas.fecha_adelanto > FIN, "adelanto"] = np.nan

cob = []
for r in fact_facturas.itertuples():
    if r.fecha_adelanto <= FIN:
        cob.append((r.id_factura, "Adelanto factoring", r.fecha_adelanto, r.adelanto))
    if r.estado == "Cobrada":
        cob.append((r.id_factura, "Saldo neto de factoring", r.fecha_pago_cliente,
                    round(r.monto_total - r.adelanto - r.costo_factoring, 2)))
fact_cobros = pd.DataFrame(cob, columns=["id_factura", "tipo", "fecha_cobro", "monto_cobrado"]).sort_values(
    "fecha_cobro").reset_index(drop=True)
fact_cobros.insert(0, "id_cobro", range(1, len(fact_cobros) + 1))

# ---------------------------------------------------------------- estado diario de flota (GPS)
est = pd.DataFrame([(k[0], k[1], e, km) for k, (e, km) in estados.items()],
                   columns=["id_camion", "fecha", "estado", "km_dia"])
todo = pd.MultiIndex.from_product([range(1, N_CAMIONES + 1), pd.date_range(INICIO, FIN)],
                                  names=["id_camion", "fecha"]).to_frame(index=False)
est = todo.merge(est, how="left", on=["id_camion", "fecha"])
est["estado"] = est.estado.fillna("Parado"); est["km_dia"] = est.km_dia.fillna(0)
est.insert(0, "id_estado", range(1, len(est) + 1))

# ---------------------------------------------------------------- calendario no se exporta (se crea en Power BI)
v_out = v.drop(columns=["sem_inicio"])
v_out["id_factura"] = v_out.id_factura.astype("Int64")
v_out = v_out[["id_viaje", "id_camion", "id_conductor", "id_cliente", "id_ruta", "id_factura", "producto",
               "fecha_salida", "fecha_llegada", "fecha_cierre", "toneladas", "ocupacion_pct", "km_cargado",
               "km_vacio", "ingreso", "galones", "llegada_a_tiempo", "dias_transito",
               "horas_espera_carga", "horas_espera_descarga"]]
dim_cliente_out = dim_cliente.drop(columns=["mult_tarifa", "espera_h"])

tablas = {"dim_camion": dim_camion, "dim_conductor": dim_conductor, "dim_cliente": dim_cliente_out,
          "dim_ruta": dim_ruta, "fact_viajes": v_out, "fact_gastos_viaje": fact_gastos,
          "fact_mantenimiento": m, "fact_costos_fijos": fact_costos_fijos, "fact_facturas": fact_facturas,
          "fact_cobros": fact_cobros, "fact_estado_flota_diario": est}
for nombre, df in tablas.items():
    df.to_csv(os.path.join(OUT, nombre + ".csv"), index=False, encoding="utf-8")
    print(f"{nombre:28s} {len(df):>7,d} filas")
