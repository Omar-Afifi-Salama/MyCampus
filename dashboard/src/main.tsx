import { createRoot } from "react-dom/client";
import { HashRouter, Routes, Route } from "react-router-dom";

import { Landing, StudentLogin, InstructorLogin } from "./ui";
import { Shell as SShell, Home as SHome, Courses, CoursePage, Health, Status } from "./student";
import { Shell as IShell, IHome, ICourses, ICourse, IStudent, INeeds, IHistory } from "./instructor";
import { CShell, CHome, CModules, CModule, CEquity, CTrends, CInstructors, CInstructor } from "./college";
import "./index.css";

createRoot(document.getElementById("root")!).render(
  <HashRouter>
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<StudentLogin />} />
      <Route path="/i/login" element={<InstructorLogin />} />
      {/* student */}
      <Route path="/s/:sid" element={<SShell page="home"><SHome /></SShell>} />
      <Route path="/s/:sid/courses" element={<SShell page="courses"><Courses /></SShell>} />
      <Route path="/s/:sid/course/:oid" element={<SShell page="courses"><CoursePage /></SShell>} />
      <Route path="/s/:sid/health" element={<SShell page="health"><Health /></SShell>} />
      <Route path="/s/:sid/status" element={<SShell page="status"><Status /></SShell>} />
      {/* instructor */}
      <Route path="/i/:iid" element={<IShell page="home"><IHome /></IShell>} />
      <Route path="/i/:iid/courses" element={<IShell page="courses"><ICourses /></IShell>} />
      <Route path="/i/:iid/course/:oid" element={<IShell page="courses"><ICourse /></IShell>} />
      <Route path="/i/:iid/course/:oid/student/:sid" element={<IShell page="courses"><IStudent /></IShell>} />
      <Route path="/i/:iid/needs" element={<IShell page="needs"><INeeds /></IShell>} />
      <Route path="/i/:iid/history" element={<IShell page="history"><IHistory /></IShell>} />
      {/* college */}
      <Route path="/college" element={<CShell page="home"><CHome /></CShell>} />
      <Route path="/college/modules" element={<CShell page="modules"><CModules /></CShell>} />
      <Route path="/college/modules/:code" element={<CShell page="modules"><CModule /></CShell>} />
      <Route path="/college/equity" element={<CShell page="equity"><CEquity /></CShell>} />
      <Route path="/college/instructors" element={<CShell page="instructors"><CInstructors /></CShell>} />
      <Route path="/college/instructors/:iid" element={<CShell page="instructors"><CInstructor /></CShell>} />
      <Route path="/college/trends" element={<CShell page="trends"><CTrends /></CShell>} />
    </Routes>
  </HashRouter>
);
