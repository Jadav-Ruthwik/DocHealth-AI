import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity, ArrowLeft, BarChart3, ChevronRight,
  Clock3, Download, FileDown, FileHeart, FileText, HeartPulse, LayoutDashboard,
  Loader2, LogIn, LogOut, Menu, MessageSquareText, RefreshCw, Search,
  Send, Settings, ShieldAlert, ShieldCheck, Sparkles, Trash2,
  UserRound, X, Upload,
} from "lucide-react";
import {
  Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";

import ReportUpload from "./components/ReportUpload";
import MedicalResults from "./components/MedicalResults";
import ProfileSettings, { ProfileAvatar } from "./components/ProfileSettings";
import api, { SESSION_KEY, messageFromError } from "./services/api";

const navigation = [
  { id: "Dashboard", icon: LayoutDashboard },
  { id: "Medical Reports", icon: FileText },
  { id: "AI Assistant", icon: MessageSquareText },
  { id: "Health Analytics", icon: BarChart3 },
  { id: "Medical History", icon: FileHeart },
  { id: "Settings", icon: Settings },
];

const dateFormat = (date) =>
  date ? new Date(date).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" }) : "Not yet";

function Warning({ children }) {
  return (
    <div className="flex gap-3 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm leading-relaxed text-amber-900">
      <ShieldAlert size={19} className="mt-0.5 shrink-0" />
      <div>{children}</div>
    </div>
  );
}

function Empty({ title, description, action }) {
  return (
    <div className="rounded-2xl border border-dashed border-slate-200 bg-white px-6 py-14 text-center">
      <FileText className="mx-auto mb-3 text-slate-300" size={32} />
      <h3 className="font-semibold text-slate-800">{title}</h3>
      <p className="mx-auto mt-2 max-w-md text-sm text-slate-500">{description}</p>
      {action}
    </div>
  );
}

function AuthScreen({ onAuthenticated }) {
  const [mode, setMode] = useState(() => window.location.hash.startsWith("#reset-password=") ? "reset" : "login");
  const [resetToken] = useState(() => {
    const fragment = window.location.hash;
    if (!fragment.startsWith("#reset-password=")) return "";
    const token = fragment.slice("#reset-password=".length);
    window.history.replaceState(null, "", window.location.pathname + window.location.search);
    return token;
  });
  const [success, setSuccess] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const submit = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    setSuccess("");
    try {
      if (mode === "forgot") {
        const response = await api.post("/api/auth/forgot-password", { email: email.trim() });
        setSuccess(response.data.message);
      } else if (mode === "reset") {
        if (!resetToken) throw new Error("The reset link is missing or invalid.");
        const response = await api.post("/api/auth/reset-password", {
          token: resetToken,
          new_password: password,
        });
        setSuccess(response.data.message);
        setPassword("");
      } else {
        const response = await api.post(
          mode === "login" ? "/api/auth/login" : "/api/auth/register",
          { email: email.trim(), password },
        );
        const { access_token, user } = response.data;
        sessionStorage.setItem(SESSION_KEY, access_token);
        onAuthenticated(user);
      }
    } catch (err) {
      setError(messageFromError(err));
    } finally {
      setBusy(false);
    }
  };

  const switchMode = (next) => {
    setMode(next);
    setPassword("");
    setError("");
    setSuccess("");
  };

  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-50 p-5">
      <div className="grid w-full max-w-5xl overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-xl lg:grid-cols-2">
        <div className="flex flex-col justify-between bg-gradient-to-br from-blue-700 via-blue-600 to-indigo-800 p-8 text-white md:p-12">
          <div className="flex items-center gap-3 text-xl font-bold">
            <span className="rounded-xl bg-white/15 p-2"><HeartPulse size={28} /></span>
            DocHealth AI
          </div>
          <div className="my-14">
            <p className="text-sm font-semibold uppercase tracking-[0.22em] text-blue-100">Your report workspace</p>
            <h1 className="mt-4 text-4xl font-bold leading-tight">Understand extracted lab results at a glance.</h1>
            <p className="mt-5 max-w-md leading-7 text-blue-100">
              Upload synthetic PDF reports, inspect extracted values, see report trends, and keep your analyses organized.
            </p>
          </div>
          <div className="flex items-center gap-2 text-sm text-blue-100">
            <ShieldCheck size={19} /> Signed-in, account-scoped report access
          </div>
        </div>
        <div className="flex flex-col justify-center p-7 md:p-12">
          <div className="mb-7">
            <p className="text-sm font-semibold text-blue-600">Welcome</p>
            <h2 className="mt-2 text-3xl font-bold text-slate-900">
              {mode === "forgot" ? "Forgot password?" : mode === "reset" ? "Set new password" : mode === "login" ? "Sign in" : "Create an account"}
            </h2>
            <p className="mt-2 text-sm text-slate-500">{mode === "forgot" ? "Enter your registered email for a secure recovery link." : mode === "reset" ? "Choose a new password with at least 10 characters." : "Your data is available only after signing in."}</p>
          </div>
          <form className="space-y-4" onSubmit={submit}>
            {mode !== "reset" && <label className="block text-sm font-semibold text-slate-700">
              Email address
              <input
                type="email" autoComplete="email" required value={email}
                onChange={(event) => setEmail(event.target.value)}
                className="mt-2 w-full rounded-xl border border-slate-200 px-4 py-3 outline-none focus:border-blue-500"
                placeholder="you@example.com"
              />
            </label>}
            {mode !== "forgot" && <label className="block text-sm font-semibold text-slate-700">
              {mode === "reset" ? "New password" : "Password"}
              <input
                type="password" required minLength={10} maxLength={128}
                autoComplete={mode === "login" ? "current-password" : "new-password"}
                value={password} onChange={(event) => setPassword(event.target.value)}
                className="mt-2 w-full rounded-xl border border-slate-200 px-4 py-3 outline-none focus:border-blue-500"
                placeholder="At least 10 characters"
              />
            </label>}
            {success && <div role="status" className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800">{success}</div>}
            {error && <div role="alert" className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</div>}
            <button disabled={busy} type="submit"
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-blue-600 px-5 py-3 font-semibold text-white hover:bg-blue-700 disabled:opacity-60">
              {busy ? <Loader2 className="animate-spin" size={18} /> : <LogIn size={18} />}
              {mode === "forgot" ? "Send recovery link" : mode === "reset" ? "Update password" : mode === "login" ? "Sign in" : "Create account"}
            </button>
          </form>
          <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
            {mode !== "login" && <button type="button" className="text-sm font-semibold text-blue-700 hover:underline" onClick={() => switchMode("login")}>Back to sign in</button>}
            {mode === "login" && <>
              <button type="button" className="text-sm font-semibold text-blue-700 hover:underline" onClick={() => switchMode("register")}>Create an account</button>
              <button type="button" className="text-sm font-semibold text-blue-700 hover:underline" onClick={() => switchMode("forgot")}>Forgot password?</button>
            </>}
          </div>
          <div className="mt-8">
            <Warning><strong>Demo only.</strong> Do not upload actual patient reports. This software is not approved for clinical use, and account security alone does not establish medical-data compliance.</Warning>
          </div>
        </div>
      </div>
    </main>
  );
}

function Stat({ icon: Icon, label, value, note }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex items-center justify-between">
        <p className="text-sm font-medium text-slate-500">{label}</p>
        <span className="rounded-xl bg-blue-50 p-2 text-blue-600"><Icon size={19} /></span>
      </div>
      <p className="mt-4 text-3xl font-bold tracking-tight text-slate-900">{value}</p>
      <p className="mt-1 text-xs text-slate-400">{note}</p>
    </div>
  );
}

function ReportList({ reports, open, remove, deletingId, showAll = false, onUpload }) {
  const items = showAll ? reports : reports.slice(0, 5);
  if (!items.length) {
    return <Empty title="No reports uploaded yet" description="Upload a synthetic medical PDF to see it here."
      action={onUpload && <button type="button" onClick={onUpload} className="mt-5 inline-flex items-center gap-2 rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700"><Upload size={17} /> Upload a PDF</button>} />;
  }
  return (
    <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
      <div className="divide-y divide-slate-100">
        {items.map((report) => (
          <div key={report.id} className="flex flex-wrap items-center gap-4 p-5 transition hover:bg-slate-50">
            <button onClick={() => open(report.id)} className="flex min-w-0 flex-1 items-center gap-4 text-left">
              <span className="rounded-xl bg-blue-50 p-3 text-blue-600"><FileText size={20} /></span>
              <span className="min-w-0">
                <span className="block truncate text-sm font-semibold text-slate-800">{report.filename}</span>
                <span className="mt-1 block text-xs text-slate-500">
                  {dateFormat(report.created_at)} · {report.total_pages} pages · {report.total_tests_extracted} tests
                </span>
              </span>
            </button>
            <div className="flex items-center gap-2">
              <button onClick={() => open(report.id)}
                className="rounded-lg px-3 py-2 text-xs font-semibold text-blue-700 hover:bg-blue-50">
                View <ChevronRight size={14} className="inline" />
              </button>
              <button aria-label={`Delete ${report.filename}`} title="Delete report"
                disabled={deletingId === report.id} onClick={() => remove(report.id)}
                className="rounded-lg border border-red-100 p-2 text-red-600 hover:bg-red-50 disabled:opacity-50">
                {deletingId === report.id ? <Loader2 size={17} className="animate-spin" /> : <Trash2 size={17} />}
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function App() {
  const [user, setUser] = useState(null);
  const [initializing, setInitializing] = useState(true);
  const [page, setPage] = useState("Dashboard");
  const [mobileMenu, setMobileMenu] = useState(false);
  const [reports, setReports] = useState([]);
  const [stats, setStats] = useState(null);
  const [selectedReport, setSelectedReport] = useState(null);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [loadingReports, setLoadingReports] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState("");
  const [assistantReport, setAssistantReport] = useState("");
  const [assistantAnswer, setAssistantAnswer] = useState(null);
  const [asking, setAsking] = useState(false);

  const logout = useCallback(() => {
    sessionStorage.removeItem(SESSION_KEY);
    setUser(null);
    setReports([]);
    setStats(null);
    setSelectedReport(null);
    setAssistantAnswer(null);
    setPage("Dashboard");
  }, []);

  const reportLoad = useCallback(async () => {
    setLoadingReports(true);
    try {
      const [history, summary] = await Promise.all([
        api.get("/api/reports"),
        api.get("/api/stats"),
      ]);
      setReports(history.data);
      setStats(summary.data);
      setError("");
    } catch (err) {
      setError(messageFromError(err));
      if (err?.response?.status === 401) logout();
    } finally {
      setLoadingReports(false);
    }
  }, [logout]);

  useEffect(() => {
    async function bootstrap() {
      if (!sessionStorage.getItem(SESSION_KEY)) {
        setInitializing(false);
        return;
      }
      try {
        const response = await api.get("/api/auth/me");
        setUser(response.data);
      } catch {
        sessionStorage.removeItem(SESSION_KEY);
      } finally {
        setInitializing(false);
      }
    }
    bootstrap();
  }, []);

  useEffect(() => {
    if (!user) return undefined;
    const timer = window.setTimeout(() => { void reportLoad(); }, 0);
    return () => window.clearTimeout(timer);
  }, [user, reportLoad]);

  const go = (next) => {
    setPage(next);
    setSelectedReport(null);
    setMobileMenu(false);
    setNotice("");
    setError("");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const openReport = async (id) => {
    setLoadingDetail(true);
    setError("");
    try {
      const response = await api.get(`/api/reports/${id}`);
      setSelectedReport(response.data);
      setPage("Medical Reports");
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      setError(messageFromError(err));
    } finally {
      setLoadingDetail(false);
    }
  };

  const deleteReport = async (id) => {
    if (!window.confirm("Permanently delete this extracted report? This cannot be undone.")) return;
    setDeletingId(id);
    setError("");
    setNotice("");
    try {
      await api.delete(`/api/reports/${id}`);
      if (selectedReport?.id === id) setSelectedReport(null);
      await reportLoad();
      setNotice("Report deleted.");
    } catch (err) {
      setError(messageFromError(err));
    } finally {
      setDeletingId(null);
    }
  };

  const downloadReport = async (id) => {
    setNotice("");
    setError("");
    try {
      const response = await api.get(`/api/reports/${id}/download`, { responseType: "blob" });
      const url = URL.createObjectURL(new Blob([response.data], { type: "application/pdf" }));
      const element = document.createElement("a");
      element.href = url;
      element.download = `DocHealthAI_Report_${id}.pdf`;
      document.body.appendChild(element);
      element.click();
      element.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      setNotice("Analysis PDF downloaded.");
    } catch (err) {
      setError(messageFromError(err));
    }
  };

  const exportReportCsv = (report) => {
    const columns = ["test_name", "value", "unit", "reference_min", "reference_max", "status"];
    const escapeCsv = (value) => {
      const normalized = String(value ?? "");
      // Prefix spreadsheet formula indicators to avoid CSV formula injection.
      const safe = /^[=+@-]/.test(normalized) ? "'" + normalized : normalized;
      return '"' + safe.replaceAll('"', '""') + '"';
    };
    const rows = [
      columns.join(","),
      ...(report.medical_results || []).map((item) =>
        columns.map((column) => escapeCsv(item[column])).join(",")
      ),
    ];
    const csv = new Blob(["\uFEFF" + rows.join("\r\n")], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(csv);
    const link = document.createElement("a");
    link.href = url;
    link.download = `DocHealthAI_Report_${report.id}.csv`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    setNotice("CSV export downloaded.");
  };

  const ask = async (event) => {
    event.preventDefault();
    if (!assistantReport || !query.trim()) return;
    setAsking(true);
    setAssistantAnswer(null);
    try {
      const response = await api.post(`/api/reports/${assistantReport}/ask`, { question: query });
      setAssistantAnswer(response.data.answer);
    } catch (err) {
      setAssistantAnswer(messageFromError(err));
    } finally {
      setAsking(false);
    }
  };

  const filteredReports = useMemo(
    () => reports.filter((r) => r.filename.toLowerCase().includes(search.toLowerCase())),
    [reports, search],
  );

  const chartData = useMemo(
    () => [...reports].reverse().slice(-10).map((r, index) => ({
      name: `#${index + 1}`,
      tests: r.total_tests_extracted,
      filename: r.filename,
    })),
    [reports],
  );

  if (initializing) {
    return <div className="flex min-h-screen items-center justify-center gap-3 text-blue-700"><Loader2 className="animate-spin" /> Connecting to DocHealth AI...</div>;
  }

  if (!user) {
    return <AuthScreen onAuthenticated={(nextUser) => { setUser(nextUser); setPage("Dashboard"); }} />;
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-800">
      <aside className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-slate-200 bg-white transition-transform lg:translate-x-0 ${mobileMenu ? "translate-x-0" : "-translate-x-full"}`}>
        <div className="flex h-20 items-center justify-between border-b border-slate-100 px-5">
          <button onClick={() => go("Dashboard")} className="flex items-center gap-3 text-left">
            <span className="rounded-xl bg-blue-600 p-2 text-white"><HeartPulse size={25} /></span>
            <span><span className="block text-lg font-bold text-slate-900">DocHealth AI</span><span className="text-xs text-slate-400">Report intelligence</span></span>
          </button>
          <button onClick={() => setMobileMenu(false)} className="lg:hidden" aria-label="Close menu"><X size={19} /></button>
        </div>
        <nav className="space-y-1 px-3 pt-7" aria-label="Main navigation">
          <p className="mb-3 px-3 text-[11px] font-bold uppercase tracking-widest text-slate-400">Workspace</p>
          {navigation.map(({ id, icon: Icon }) => (
            <button key={id} onClick={() => go(id)}
              className={`flex w-full items-center gap-3 rounded-xl px-4 py-3 text-left text-sm transition ${page === id ? "bg-blue-50 font-semibold text-blue-700" : "text-slate-500 hover:bg-slate-50 hover:text-slate-900"}`}>
              <Icon size={19} /> {id}
            </button>
          ))}
        </nav>
        <div className="mt-auto space-y-4 p-4">
          <Warning>Demonstration only. Use fictional test reports, not patient information.</Warning>
          <button onClick={logout} className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-sm font-semibold text-slate-600 hover:bg-slate-100">
            <LogOut size={18} /> Sign out
          </button>
        </div>
      </aside>

      {mobileMenu && <button aria-label="Close navigation" className="fixed inset-0 z-30 bg-slate-900/40 lg:hidden" onClick={() => setMobileMenu(false)} />}
      <main className="min-w-0 lg:ml-64">
        <header className="sticky top-0 z-20 flex h-16 items-center gap-3 border-b border-slate-200 bg-white/95 px-5 backdrop-blur md:px-8">
          <button className="lg:hidden" aria-label="Open navigation" onClick={() => setMobileMenu(true)}><Menu size={22} /></button>
          <p className="text-sm font-medium text-slate-500">{page}</p>
          <button type="button" onClick={() => go("Settings")}
            title="Edit your profile"
            className="ml-auto flex items-center gap-2 rounded-xl border border-slate-200 px-2 py-1.5 text-left text-sm hover:bg-slate-50">
            <ProfileAvatar user={user} />
            <span className="hidden max-w-36 truncate font-semibold sm:block">{user.display_name || user.email}</span>
          </button>
        </header>

        <div className="mx-auto max-w-[1400px] space-y-7 p-5 md:p-8">
          <div>
            <p className="text-sm font-semibold text-blue-600">Workspace / {page}</p>
            <h1 className="mt-1 text-3xl font-bold tracking-tight text-slate-900">
              {selectedReport ? "Medical Report Details" : page}
            </h1>
            <p className="mt-2 text-sm text-slate-500">
              {selectedReport ? "Review your extracted test results and reference limits." : "Your personal report analysis workspace."}
            </p>
          </div>
          {notice && <div role="status" className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800">{notice}</div>}
          {error && <div role="alert" className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">{error}</div>}

          {loadingDetail && <div className="flex items-center justify-center gap-2 rounded-xl bg-white p-10"><Loader2 className="animate-spin text-blue-600" /> Loading report...</div>}

          {selectedReport && !loadingDetail && (
            <section className="space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <button onClick={() => setSelectedReport(null)} className="flex items-center gap-2 text-sm font-semibold text-blue-700 hover:underline"><ArrowLeft size={17} /> Back to reports</button>
                <div className="flex flex-wrap items-center gap-2">
                  <button onClick={() => exportReportCsv(selectedReport)} className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"><FileDown size={16} /> Export CSV</button>
                  <button onClick={() => downloadReport(selectedReport.id)} className="flex items-center gap-2 rounded-xl bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"><Download size={16} /> Download analysis PDF</button>
                </div>
              </div>
              <MedicalResults data={selectedReport} />
              <details className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <summary className="cursor-pointer select-none font-semibold text-blue-700">
                  View all text read from the PDF (including tests not identified)
                </summary>
                <p className="mt-3 text-sm text-slate-500">
                  This is the raw text recovered from the PDF or OCR. It can include tests that
                  automated table extraction missed. Always compare it with the original PDF.
                </p>
                <pre className="mt-4 max-h-96 overflow-auto whitespace-pre-wrap break-words rounded-xl bg-slate-50 p-4 text-xs leading-6 text-slate-800">{selectedReport.extracted_text || "No readable text was stored for this report."}</pre>
              </details>
              <Warning>Structured results include supported and unfamiliar test names when the parser can confidently identify a row. OCR may still miss or misread results. Check the full extracted text and original PDF before relying on an analysis.</Warning>
            </section>
          )}

          {!selectedReport && page === "Dashboard" && (
            <>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
                <Stat icon={FileText} label="Total Reports" value={stats?.total_reports ?? "—"} note="Your saved analyses" />
                <Stat icon={Activity} label="Extracted Tests" value={stats?.total_extracted_tests ?? "—"} note="Recognized measurements" />
                <Stat icon={ShieldAlert} label="Outside Reference" value={stats?.outside_reference_count ?? "—"} note="Matches against printed limits" />
                <Stat icon={Clock3} label="Last Updated" value={stats?.last_updated ? new Date(stats.last_updated).toLocaleDateString() : "Not yet"} note="Latest saved report" />
              </div>
              <section>
                <h2 className="mb-4 text-xl font-bold text-slate-900">Analyze a Medical Report</h2>
                <ReportUpload onReportUploaded={reportLoad} onOpenReport={openReport} />
              </section>
              <section>
                <div className="mb-4 flex items-center justify-between gap-3">
                  <h2 className="text-xl font-bold text-slate-900">Recent Medical Reports</h2>
                  <button onClick={() => go("Medical Reports")} className="text-sm font-semibold text-blue-700 hover:underline">View all</button>
                </div>
                <ReportList reports={reports} open={openReport} remove={deleteReport} deletingId={deletingId} onUpload={() => go("Dashboard")} />
              </section>
            </>
          )}

          {!selectedReport && page === "Medical Reports" && (
            <section className="space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <label className="flex min-w-0 flex-1 items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-3 sm:max-w-md">
                  <Search size={17} className="text-slate-400" />
                  <input className="w-full bg-transparent text-sm outline-none" placeholder="Search reports..." value={search} onChange={(e) => setSearch(e.target.value)} />
                </label>
                <button type="button" onClick={() => go("Dashboard")} className="flex items-center gap-2 rounded-xl bg-blue-600 px-4 py-3 text-sm font-semibold text-white hover:bg-blue-700"><Upload size={16}/> Upload new</button>
                <button disabled={loadingReports} onClick={reportLoad} className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold hover:bg-slate-50">
                  <RefreshCw size={16} className={loadingReports ? "animate-spin" : ""} /> Refresh
                </button>
              </div>
              {search.trim() && filteredReports.length === 0 ? (
                <Empty title="No matching reports" description="Try a different filename or clear the search."
                  action={<button type="button" onClick={() => setSearch("")}
                    className="mt-5 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold hover:bg-slate-50">
                    Clear search
                  </button>} />
              ) : (
                <ReportList showAll reports={filteredReports} open={openReport} remove={deleteReport} deletingId={deletingId} onUpload={() => go("Dashboard")} />
              )}
              <p className="text-xs text-slate-400">Stored reports are scoped to your account. The original PDFs are not stored.</p>
            </section>
          )}

          {!selectedReport && page === "AI Assistant" && (
            <section className="space-y-5">
              <Warning><strong>Rule-based report assistant.</strong> This feature answers limited questions from the values already extracted. It is not a generative medical chatbot and does not offer diagnoses or treatment.</Warning>
              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <div className="mb-5 flex items-center gap-3">
                  <span className="rounded-xl bg-purple-50 p-3 text-purple-600"><Sparkles size={23} /></span>
                  <div><h2 className="font-bold text-slate-900">Ask about a report</h2><p className="mt-1 text-sm text-slate-500">Summaries and printed reference-limit comparisons</p></div>
                </div>
                {!reports.length ? <Empty title="No reports to analyze" description="Upload a synthetic report first." action={<button type="button" onClick={() => go("Dashboard")} className="mt-5 rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700">Upload a report</button>} /> : (
                  <form onSubmit={ask} className="space-y-4">
                    <label className="block text-sm font-semibold text-slate-700">Select a saved report
                      <select required value={assistantReport} onChange={(e) => { setAssistantReport(e.target.value); setAssistantAnswer(null); }}
                        className="mt-2 w-full rounded-xl border border-slate-200 bg-white px-4 py-3 outline-none focus:border-blue-500">
                        <option value="">Choose a report</option>
                        {reports.map((r) => <option key={r.id} value={r.id}>{r.filename} — {dateFormat(r.created_at)}</option>)}
                      </select>
                    </label>
                    <label className="block text-sm font-semibold text-slate-700">Your question
                      <input required minLength={3} maxLength={300} value={query} onChange={(e) => setQuery(e.target.value)}
                        placeholder="Which values are outside range?" className="mt-2 w-full rounded-xl border border-slate-200 px-4 py-3 outline-none focus:border-blue-500" />
                    </label>
                    <button type="submit" disabled={asking || !assistantReport} className="flex items-center gap-2 rounded-xl bg-blue-600 px-5 py-3 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-50">
                      {asking ? <Loader2 size={16} className="animate-spin" /> : <Send size={16} />} Ask assistant
                    </button>
                  </form>
                )}
                {assistantAnswer && (
                  <div role="status" className="mt-6 rounded-xl border border-blue-100 bg-blue-50 p-5 text-sm leading-7 text-slate-800">
                    <p className="mb-2 font-bold text-blue-700">Report summary</p>{assistantAnswer}
                  </div>
                )}
              </div>
            </section>
          )}

          {!selectedReport && page === "Health Analytics" && (
            <section className="space-y-5">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                <Stat icon={FileText} label="Saved Reports" value={stats?.total_reports ?? 0} note="Analyses per account" />
                <Stat icon={Activity} label="Recognized Tests" value={stats?.total_extracted_tests ?? 0} note="Counts, not diagnoses" />
                <Stat icon={ShieldAlert} label="Outside Reference" value={stats?.outside_reference_count ?? 0} note="Results requiring verification" />
              </div>
              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <h2 className="text-lg font-bold">Extracted tests per report</h2>
                <p className="mt-1 text-sm text-slate-500">Latest 10 saved reports · based on recognized results only</p>
                {chartData.length ? (
                  <div className="mt-6 h-72">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={chartData}>
                        <CartesianGrid strokeDasharray="3 3" vertical={false} />
                        <XAxis dataKey="name" fontSize={12} />
                        <YAxis allowDecimals={false} fontSize={12} />
                        <Tooltip formatter={(value) => [value, "Extracted tests"]} />
                        <Bar dataKey="tests" fill="#2563eb" radius={[5, 5, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                ) : <Empty title="No analytics yet" description="Upload a synthetic report to generate actual counts." action={<button type="button" onClick={() => go("Dashboard")} className="mt-5 rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700">Upload a report</button>} />}
              </div>
              <Warning>Analytics reflect only the values successfully extracted. They are not health-risk scores or medical conclusions.</Warning>
            </section>
          )}

          {!selectedReport && page === "Medical History" && (
            <section className="space-y-5">
              <div className="rounded-2xl border border-slate-200 bg-white p-6">
                <h2 className="text-lg font-bold">Your saved report timeline</h2>
                <p className="mt-1 text-sm text-slate-500">Most recent analyses first. This is a document activity history, not a clinical record.</p>
              </div>
              {reports.length ? (
                <div className="space-y-3">
                  {reports.map((r) => (
                    <button key={r.id} onClick={() => openReport(r.id)} className="flex w-full items-center gap-4 rounded-xl border border-slate-200 bg-white p-5 text-left hover:border-blue-200 hover:bg-blue-50/30">
                      <span className="rounded-lg bg-blue-50 p-3 text-blue-600"><Clock3 size={18} /></span>
                      <span className="min-w-0 flex-1"><strong className="block truncate text-sm">{r.filename}</strong><span className="mt-1 block text-xs text-slate-500">{dateFormat(r.created_at)} · {r.total_tests_extracted} recognized tests</span></span>
                      <ChevronRight className="text-slate-400" size={18} />
                    </button>
                  ))}
                </div>
              ) : <Empty title="No history yet" description="Your uploaded report history will appear here." action={<button type="button" onClick={() => go("Dashboard")} className="mt-5 rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700">Upload a report</button>} />}
            </section>
          )}

          {!selectedReport && page === "Settings" && (
            <section className="space-y-5">
              <ProfileSettings user={user} onProfileChange={(updated) => setUser(updated)} />
              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <h2 className="flex items-center gap-2 text-lg font-bold"><UserRound size={20} className="text-blue-600" /> Account</h2>
                <p className="mt-4 text-sm text-slate-500">Signed in as</p>
                <p className="mt-1 font-semibold text-slate-900">{user.email}</p>
                <p className="mt-3 text-xs text-slate-400">Your session ends after 12 hours, on sign-out, or when this browser tab is closed.</p>
                <button onClick={logout} className="mt-5 flex items-center gap-2 rounded-xl border border-slate-200 px-4 py-2.5 text-sm font-semibold hover:bg-slate-50"><LogOut size={17} /> Sign out</button>
              </div>
              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <h2 className="flex items-center gap-2 text-lg font-bold"><ShieldCheck className="text-blue-600" size={20} /> Data management</h2>
                <p className="mt-2 text-sm text-slate-500">Delete saved extraction results individually. The original PDF is not stored by this application.</p>
                <button onClick={() => go("Medical Reports")} className="mt-5 rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700">Manage my reports</button>
              </div>
              <Warning>Do not use real patient information. Although report endpoints require authentication, this demo has not completed security testing, data-retention design, or medical regulatory review.</Warning>
            </section>
          )}
          <footer className="border-t border-slate-200 pt-5 text-center text-xs text-slate-400">
            © {new Date().getFullYear()} DocHealth AI · Educational demonstration · Not a diagnostic tool
          </footer>
        </div>
      </main>
    </div>
  );
}

export default App;
