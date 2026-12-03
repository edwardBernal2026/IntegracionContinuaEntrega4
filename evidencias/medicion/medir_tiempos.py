"""Reúne los tiempos medidos de Jenkins, GitHub Actions y CircleCI para los mismos commits.
Escribe tiempos.csv y resumen.txt en esta carpeta.

Uso: python3 evidencias/medicion/medir_tiempos.py   (Jenkins en http://localhost:8081; usuario y clave de Jenkins
     en JENKINS_USER y JENKINS_PASSWORD; las APIs de GitHub y CircleCI son públicas)
"""
import base64
import csv
import json
import os
import pathlib
import re
import statistics
import subprocess
import urllib.request
from datetime import datetime, timezone

BASE = pathlib.Path(__file__).parent
REPO_LOCAL = BASE.parent.parent
SALIDA = BASE
SALIDA.mkdir(exist_ok=True)
GH = "edwardBernal2026/IntegracionContinuaEntrega4"
CIRCLE = "circleci/L2XMALb8vE1kHoaHeqXQ65/YEqcx3RwE1nDbkSBrBgzJc"
JENKINS = "http://localhost:8081/job/notas-pipeline"
USUARIO = os.environ.get("JENKINS_USER", "estudiante")
CLAVE = os.environ.get("JENKINS_PASSWORD", "cambiar-esta-clave")
AUTH = "Basic " + base64.b64encode(f"{USUARIO}:{CLAVE}".encode()).decode()


def get(url, auth=None):
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "medir-tiempos"})
    if auth:
        req.add_header("Authorization", auth)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def iso(t):
    t = t.replace("Z", "+00:00")
    m = re.match(r"(.*?)(\.\d+)?([+-]\d\d:\d\d)$", t)
    frac = (m.group(2) or ".0")[1:7].ljust(6, "0")
    return datetime.fromisoformat(f"{m.group(1)}.{frac}{m.group(3)}")


def commit_time(sha):
    out = subprocess.run(["git", "-C", str(REPO_LOCAL), "log", "-1", "--format=%cI|%s", sha],
                         capture_output=True, text=True).stdout.strip()
    fecha, _, msg = out.partition("|")
    return datetime.fromisoformat(fecha), msg


def medianas(filas):
    """Medianas por motor (las que usa la comparación del documento); excluye etiquetas y pipelines con error."""
    salida = []
    for motor in ["Jenkins", "CircleCI", "GitHub Actions"]:
        fs = [x for x in filas if x[0] == motor and not x[3].startswith("etiqueta") and x[4] != "ERRORED"]
        dur = [int(x[5]) for x in fs]
        esp = [int(x[6]) for x in fs]
        fallidos = sum(1 for x in fs if x[4] == "FAILURE")
        salida.append(f"{motor}: n={len(fs)} (fallidos {fallidos}) duración mediana {statistics.median(dur):.0f} s, "
                      f"media {statistics.mean(dur):.0f} s, rango {min(dur)}-{max(dur)} s | "
                      f"push→inicio mediana {statistics.median(esp):.0f} s, rango {min(esp)}-{max(esp)} s")
        if motor == "GitHub Actions":
            partes = []
            for job in ["build-and-test", "publicar-imagenes"]:
                v = [int(m.group(1)) for x in fs for m in [re.search(rf"{job} (\d+)s", x[8])] if m]
                partes.append(f"job {job}: mediana {statistics.median(v):.0f} s (rango {min(v)}-{max(v)}, n={len(v)})")
            salida.append("   " + "; ".join(partes))
    return salida


filas = []

# ---- Jenkins ----
datos = get(f"{JENKINS}/api/json?tree=builds[number,result,timestamp,duration,actions[lastBuiltRevision[SHA1],causes[shortDescription]]]", AUTH)
for b in datos["builds"]:
    sha = next((a["lastBuiltRevision"]["SHA1"] for a in b["actions"] if a and "lastBuiltRevision" in a), None)
    causa = next((c["shortDescription"] for a in b["actions"] if a and "causes" in a for c in a["causes"]), "")
    if not sha or b["number"] < 2:  # el #1 ejecutó el pipeline anterior
        continue
    inicio = datetime.fromtimestamp(b["timestamp"] / 1000, tz=timezone.utc)
    ct, msg = commit_time(sha)
    filas.append(["Jenkins", f"#{b['number']}", sha[:7], msg, b["result"], round(b["duration"] / 1000),
                  round((inicio - ct).total_seconds()), causa, ""])

# ---- GitHub Actions ----
runs = get(f"https://api.github.com/repos/{GH}/actions/runs?per_page=100")["workflow_runs"]
for r in runs:
    if r["name"] != "Docker CI" or r["status"] != "completed" or r["event"] != "push":
        continue
    jobs = get(r["jobs_url"])["jobs"]
    dur_jobs = {j["name"]: (iso(j["completed_at"]) - iso(j["started_at"])).total_seconds()
                for j in jobs if j.get("started_at") and j.get("completed_at") and j["conclusion"] != "skipped"}
    total = (iso(r["updated_at"]) - iso(r["run_started_at"])).total_seconds()
    ct, msg = commit_time(r["head_sha"])
    espera = (iso(r["run_started_at"]) - ct).total_seconds()
    filas.append(["GitHub Actions", f"#{r['run_number']}", r["head_sha"][:7], msg if r["head_branch"] == "main" else f"etiqueta {r['head_branch']}",
                  "SUCCESS" if r["conclusion"] == "success" else "FAILURE", round(total), round(espera),
                  "push", "; ".join(f"{k} {round(v)}s" for k, v in dur_jobs.items())])

# ---- CircleCI ----
pipes = get(f"https://circleci.com/api/v2/project/{CIRCLE}/pipeline")["items"]
for p in pipes:
    gh = p.get("trigger_parameters", {}).get("github_app", {})
    sha = gh.get("checkout_sha", "")
    ref = gh.get("full_ref", "")
    if not sha:  # pipeline con error de configuración (sin commit asociado)
        filas.append(["CircleCI", f"#{p['number']}", "", "etiqueta sin .circleci/config.yml", "ERRORED", 0, 0,
                      "push de etiqueta", "; ".join(e.get("message", "")[:80] for e in p.get("errors", []))])
        continue
    wfs = get(f"https://circleci.com/api/v2/pipeline/{p['id']}/workflow")["items"]
    for w in wfs:
        if not w.get("stopped_at"):
            continue
        total = (iso(w["stopped_at"]) - iso(w["created_at"])).total_seconds()
        ct, msg = commit_time(sha)
        espera = (iso(w["created_at"]) - ct).total_seconds()
        etiqueta = ref.replace("refs/tags/", "") if ref.startswith("refs/tags/") else ""
        filas.append(["CircleCI", f"#{p['number']}", sha[:7], f"etiqueta {etiqueta}" if etiqueta else msg,
                      "SUCCESS" if w["status"] == "success" else "FAILURE", round(total), round(espera), "push", ""])

# Créditos de CircleCI por workflow (Insights)
creditos = get(f"https://circleci.com/api/v2/insights/{CIRCLE}/workflows/ci?branch=main")["items"]

with open(SALIDA / "tiempos.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["motor", "build", "commit", "mensaje", "resultado", "duracion_s", "push_a_inicio_s", "causa", "jobs"])
    w.writerows(sorted(filas, key=lambda x: (x[0], x[2])))

lineas = []
for motor in ["Jenkins", "CircleCI", "GitHub Actions"]:
    fs = [x for x in filas if x[0] == motor and not x[3].startswith("etiqueta") and x[4] != "ERRORED"]
    dur = [x[5] for x in fs]
    esp = [x[6] for x in fs]
    lineas.append(f"{motor}: {len(fs)} builds | duración media {statistics.mean(dur):.0f} s (mín {min(dur)}, máx {max(dur)}) | "
                  f"del push al inicio: media {statistics.mean(esp):.0f} s (mín {min(esp)}, máx {max(esp)})")
cred = [c["credits_used"] for c in creditos]
lineas.append(f"CircleCI créditos por ejecución: media {statistics.mean(cred):.1f} (mín {min(cred)}, máx {max(cred)}); {len(cred)} ejecuciones en main")
lineas.extend(medianas(filas))
(SALIDA / "resumen.txt").write_text("\n".join(lineas) + "\n", encoding="utf-8")
print("\n".join(lineas))
