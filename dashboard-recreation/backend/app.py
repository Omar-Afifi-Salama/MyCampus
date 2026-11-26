"""Run:  python -m backend.app   then open http://localhost:5000"""
from flask import Flask, jsonify, send_from_directory, abort
from . import config as C, data as D, college as CL
app = Flask(__name__, static_folder=None)

@app.get("/")
def index(): return send_from_directory(C.ROOT / "frontend", "index.html")
@app.get("/assets/<path:p>")
def assets(p): return send_from_directory(C.ROOT / "assets", p)

@app.get("/api/login/<sid>")
def login(sid):
    s = D.student(sid.strip())
    return jsonify(s) if s else abort(404)
@app.get("/api/home/<sid>")
def home(sid): return jsonify(D.home(sid))
@app.get("/api/courses/<sid>")
def courses(sid): return jsonify(D.courses(sid))
@app.get("/api/course/<sid>/<oid>")
def course(sid, oid): return jsonify(D.course_detail(sid, oid) or abort(404))
@app.get("/api/wellbeing/<sid>")
def wellbeing(sid): return jsonify(D.wellbeing(sid))
@app.get("/api/status/<sid>")
def status(sid): return jsonify(D.status(sid))
@app.get("/api/instructor/login/<iid>")
def ilogin(iid): return jsonify(D.instructor(iid.strip()) or abort(404))
@app.get("/api/instructor/<iid>/home")
def ihome(iid): return jsonify(D.instructor_home(iid))
@app.get("/api/instructor/<iid>/attention")
def iattention(iid): return jsonify(D.instructor_attention(iid))
@app.get("/api/instructor/<iid>/history")
def ihistory(iid): return jsonify(D.instructor_history(iid))
@app.get("/api/instructor/<iid>/courses")
def icourses(iid): return jsonify(D.instructor_courses(iid))
@app.get("/api/instructor/<iid>/course/<oid>")
def icourse(iid, oid):
    if not D.owns(iid, oid): abort(403)   # instructors only see their own offerings
    return jsonify(D.instructor_course(iid, oid))
@app.get("/api/instructor/<iid>/student/<oid>/<sid>")
def istudent(iid, oid, sid):
    if not D.owns(iid, oid): abort(403)
    return jsonify(D.instructor_student(iid, oid, sid) or abort(404))
@app.get("/api/nature")
def nature():
    return jsonify(sorted(p.name for p in (C.ROOT / "assets" / "nature").glob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}))

@app.get("/api/college/home")
def chome(): return jsonify(CL.campus_home())
@app.get("/api/college/modules")
def cmodules(): return jsonify(CL.modules_table())
@app.get("/api/college/module/<code>")
def cmodule(code): return jsonify(CL.module_detail(code) or abort(404))
@app.get("/api/college/equity")
def cequity(): return jsonify(CL.equity())
@app.get("/api/college/trends")
def ctrends(): return jsonify(CL.trends())

if __name__ == "__main__":
    app.run(debug=True)
