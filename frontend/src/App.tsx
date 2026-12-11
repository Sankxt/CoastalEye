import { useEffect, useMemo, useState } from "react";
import { Navigate, Route, Routes, useLocation, useNavigate } from "react-router-dom";

import Login from "./components/Login";
import Register from "./components/Register";
import CitizenDashboard from "./components/CitizenDashboard";
import AdminDashboard from "./components/AdminDashboard";
import SuperAdminDashboard from "./components/SuperAdminDashboard";
import ModeratorReportReview from "./components/ModeratorReportReview";
import CoastalMapDashboard from "./components/CoastalMapDashboard";

import {
  API_BASE_URL,
  getAccessToken,
  getHazardEvents,
  getHazardEventDetail,
  reviewHazardEvent,
  verifyHazardEvent,
  rejectHazardEvent,
} from "./services/api";

import type {
  HazardEvent,
  HazardEventDetail,
  EventStatus,
} from "./types/hazardEvent";

import "./App.css";
import { useAuth } from "./auth/AuthContext";

type ActiveTab =
  | "dashboard"
  | "hazards"
  | "evidence"
  | "verified";

function getDashboardPath(role: string): string {
  if (role === "CITIZEN") {
    return "/citizen";
  }
  if (role === "SUPER_ADMIN") {
    return "/admin";
  }
  if (role === "ADMIN") {
    return "/administrator";
  }
  if (role === "AUTHORITY") {
    return "/coastal-map";
  }
  return "/moderator";
}

function getMediaUrl(mediaUrl: string): string {
  if (
    mediaUrl.startsWith("http://") ||
    mediaUrl.startsWith("https://")
  ) {
    return mediaUrl;
  }

  if (mediaUrl.startsWith("/")) {
    return `${API_BASE_URL}${mediaUrl}`;
  }

  return `${API_BASE_URL}/${mediaUrl}`;
}

function App() {
  const navigate = useNavigate();
  const location = useLocation();
  const {
    user: currentUser,
    isAuthenticated: loggedIn,
    isLoading: authRestoring,
    sessionExpired,
    logout,
  } = useAuth();

  /*
   * ============================================================
   * DASHBOARD STATE
   * ============================================================
   */

  const [events, setEvents] =
    useState<HazardEvent[]>([]);

  const [selectedEvent, setSelectedEvent] =
    useState<HazardEventDetail | null>(null);

  const [loading, setLoading] =
    useState(true);

  const [detailLoading, setDetailLoading] =
    useState(false);

  const [actionLoading, setActionLoading] =
    useState(false);

  const [error, setError] =
    useState<string | null>(null);

  const [successMessage, setSuccessMessage] =
    useState<string | null>(null);

  const [notes, setNotes] =
    useState("");

  const [eventSearch, setEventSearch] =
    useState("");

  /*
   * ============================================================
   * SIDEBAR / NAVIGATION
   * ============================================================
   */

  const [activeTab, setActiveTab] =
    useState<ActiveTab>("dashboard");

  /*
   * ============================================================
   * LOAD HAZARD EVENTS
   * ============================================================
   */

  async function loadEvents() {
    if (!getAccessToken()) {
      setLoading(false);
      return;
    }

    try {
      setLoading(true);
      setError(null);

      const data =
        await getHazardEvents(50);

      setEvents(data);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load hazard events."
      );
    } finally {
      setLoading(false);
    }
  }

  /*
   * ============================================================
   * OPEN EVENT DETAILS
   * ============================================================
   */

  async function openEvent(eventId: number) {
    try {
      setDetailLoading(true);
      setError(null);
      setSuccessMessage(null);

      const detail =
        await getHazardEventDetail(eventId);

      setSelectedEvent(detail);
      setNotes("");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load event details."
      );
    } finally {
      setDetailLoading(false);
    }
  }

  /*
   * ============================================================
   * LOAD EVENTS AFTER LOGIN
   * ============================================================
   */

  useEffect(() => {
    if (
      !loggedIn ||
      !currentUser ||
      (currentUser.role === "SUPER_ADMIN" &&
        location.pathname !== "/moderator" &&
        location.pathname !== "/moderator/reports") ||
      location.pathname === "/moderator/reports"
    ) {
      return;
    }

    let isCurrent = true;
    getHazardEvents(50)
      .then((data) => {
        if (isCurrent) {
          setEvents(data);
        }
      })
      .catch((loadError: unknown) => {
        if (isCurrent) {
          setError(
            loadError instanceof Error
              ? loadError.message
              : "Unable to load hazard events.",
          );
        }
      })
      .finally(() => {
        if (isCurrent) {
          setLoading(false);
        }
      });

    return () => {
      isCurrent = false;
    };
  }, [loggedIn, currentUser, location.pathname]);

  /*
   * ============================================================
   * STATISTICS
   * ============================================================
   */

  const statistics = useMemo(() => {
    return {
      detected: events.filter(
        (event) =>
          event.status === "DETECTED"
      ).length,

      review: events.filter(
        (event) =>
          event.status === "UNDER_REVIEW"
      ).length,

      verified: events.filter(
        (event) =>
          event.status === "VERIFIED"
      ).length,

      rejected: events.filter(
        (event) =>
          event.status === "REJECTED"
      ).length,
    };
  }, [events]);

  /*
   * ============================================================
   * EVENTS DISPLAYED IN CURRENT TAB
   * ============================================================
   */

  const displayedEvents = useMemo(() => {
    let tabEvents: HazardEvent[];

    switch (activeTab) {
      case "verified":
        tabEvents = events.filter(
          (event) =>
            event.status === "VERIFIED"
        );
        break;

      case "evidence":
        tabEvents = events.filter(
          (event) =>
            event.source_count > 0
        );
        break;

      case "hazards":
        tabEvents = events;
        break;

      case "dashboard":
      default:
        tabEvents = events.filter(
          (event) =>
            event.status === "DETECTED" ||
            event.status === "UNDER_REVIEW"
        );
    }

    const query = eventSearch.trim().toLowerCase();
    if (!query) {
      return tabEvents;
    }

    return tabEvents.filter((event) =>
      [
        event.title,
        event.location_name ?? "",
        event.hazard_type,
        event.severity,
        event.status,
        String(event.id),
        `${event.latitude}, ${event.longitude}`,
      ]
        .some((value) => value.toLowerCase().includes(query))
    );
  }, [events, activeTab, eventSearch]);

  /*
   * ============================================================
   * TAB TITLE
   * ============================================================
   */

  const tabTitle = useMemo(() => {
    switch (activeTab) {
      case "hazards":
        return "Hazard Events";

      case "evidence":
        return "Evidence Sources";

      case "verified":
        return "Verified Hazard Events";

      case "dashboard":
      default:
        return "Events Awaiting Review";
    }
  }, [activeTab]);

  /*
   * ============================================================
   * TAB DESCRIPTION
   * ============================================================
   */

  const tabDescription = useMemo(() => {
    switch (activeTab) {
      case "hazards":
        return "Review all detected and correlated coastal hazard events.";

      case "evidence":
        return "Evidence collected from hazard reports and social media sources.";

      case "verified":
        return "Hazard events that have been verified by moderators.";

      case "dashboard":
      default:
        return "Events that require moderator attention before final verification.";
    }
  }, [activeTab]);

  /*
   * ============================================================
   * UPDATE EVENT IN LOCAL STATE
   * ============================================================
   */

  function updateEventInState(
    updated: HazardEvent
  ) {
    setEvents((current) =>
      current.map((event) =>
        event.id === updated.id
          ? updated
          : event
      )
    );

    setSelectedEvent((current) =>
      current
        ? {
          ...current,
          ...updated,
        }
        : null
    );
  }

  /*
   * ============================================================
   * REVIEW EVENT
   * ============================================================
   */

  async function handleReview() {
    if (!selectedEvent) {
      return;
    }

    if (
      selectedEvent.status !== "DETECTED"
    ) {
      return;
    }

    try {
      setActionLoading(true);
      setError(null);
      setSuccessMessage(null);

      const updated =
        await reviewHazardEvent(
          selectedEvent.id,
          notes
        );

      updateEventInState(updated);

      setSuccessMessage(
        `Event #${updated.id} is now under moderator review.`
      );

      setNotes("");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to move event into review."
      );
    } finally {
      setActionLoading(false);
    }
  }

  /*
   * ============================================================
   * VERIFY EVENT
   * ============================================================
   */

  async function handleVerify() {
    if (!selectedEvent) {
      return;
    }

    const confirmed = window.confirm(
      `Verify event #${selectedEvent.id} as a confirmed coastal hazard?`
    );

    if (!confirmed) {
      return;
    }

    try {
      setActionLoading(true);
      setError(null);
      setSuccessMessage(null);

      const updated =
        await verifyHazardEvent(
          selectedEvent.id,
          notes
        );

      updateEventInState(updated);

      setSuccessMessage(
        `Event #${updated.id} has been verified successfully.`
      );

      setNotes("");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to verify event."
      );
    } finally {
      setActionLoading(false);
    }
  }

  /*
   * ============================================================
   * REJECT EVENT
   * ============================================================
   */

  async function handleReject() {
    if (!selectedEvent) {
      return;
    }

    const confirmed = window.confirm(
      `Reject event #${selectedEvent.id}? This event will be marked as invalid.`
    );

    if (!confirmed) {
      return;
    }

    try {
      setActionLoading(true);
      setError(null);
      setSuccessMessage(null);

      const updated =
        await rejectHazardEvent(
          selectedEvent.id,
          notes
        );

      updateEventInState(updated);

      setSuccessMessage(
        `Event #${updated.id} has been rejected.`
      );

      setNotes("");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to reject event."
      );
    } finally {
      setActionLoading(false);
    }
  }

  /*
   * ============================================================
   * LOGOUT
   * ============================================================
   */

  function handleLogout() {
    logout();

    setEvents([]);
    setSelectedEvent(null);
    setError(null);
    setSuccessMessage(null);

    setActiveTab("dashboard");
    navigate("/login");
  }

  /*
   * ============================================================
   * LOGIN SCREEN
   * ============================================================
   */

  if (authRestoring) {
    return (
      <div className="login-page">
        <div className="login-card">
          <div className="login-logo">C</div>
          <h1>CoastalEye</h1>
          <p className="login-subtitle">Restoring secure session...</p>
        </div>
      </div>
    );
  }

  if (!loggedIn) {
    return (
      <Routes>
        <Route
          path="/register"
          element={
            <Register
              sessionExpired={sessionExpired}
              onRegister={(user) => {
                navigate(getDashboardPath(user.role));
              }}
            />
          }
        />
        <Route
          path="/login"
          element={
            <Login
              sessionExpired={sessionExpired}
              onLogin={(user) => {
                navigate(getDashboardPath(user.role));
              }}
            />
          }
        />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    );
  }

  /*
   * ============================================================
   * ROLE-BASED DASHBOARD
   * ============================================================
   *
   * CITIZEN
   *     → CitizenDashboard
   *
   * MODERATOR
   *     → Existing Moderator Dashboard
   *
   * ADMIN
   *     → Operational Administration Dashboard
   *
   * SUPER_ADMIN
   *     → Administration Console (with optional moderation workspace)
   *
   * OAuth2/JWT authentication is unchanged.
   */

  if (!currentUser) {
    return <Navigate to="/login" replace />;
  }

  if (
    location.pathname === "/login" ||
    location.pathname === "/register" ||
    location.pathname === "/"
  ) {
    return (
      <Navigate
        to={getDashboardPath(currentUser.role)}
        replace
      />
    );
  }

  if (
    currentUser.role === "SUPER_ADMIN" &&
    location.pathname !== "/admin" &&
    location.pathname !== "/moderator" &&
    location.pathname !== "/moderator/reports" &&
    location.pathname !== "/coastal-map"
  ) {
    return <Navigate to="/admin" replace />;
  }

  if (
    currentUser.role === "ADMIN" &&
    location.pathname !== "/administrator" &&
    location.pathname !== "/moderator" &&
    location.pathname !== "/moderator/reports" &&
    location.pathname !== "/coastal-map"
  ) {
    return <Navigate to="/administrator" replace />;
  }

  if (
    location.pathname === "/administrator" &&
    currentUser.role !== "ADMIN"
  ) {
    return <Navigate to={getDashboardPath(currentUser.role)} replace />;
  }

  if (
    currentUser.role !== "SUPER_ADMIN" &&
    location.pathname === "/admin"
  ) {
    return <Navigate to={getDashboardPath(currentUser.role)} replace />;
  }

  if (
    location.pathname === "/citizen" &&
    currentUser.role !== "CITIZEN"
  ) {
    return <Navigate to={getDashboardPath(currentUser.role)} replace />;
  }

  if (location.pathname === "/coastal-map") {
    const mapRoles = [
      "CITIZEN",
      "MODERATOR",
      "AUTHORITY",
      "ADMIN",
      "SUPER_ADMIN",
    ];
    if (!mapRoles.includes(currentUser.role)) {
      return <Navigate to={getDashboardPath(currentUser.role)} replace />;
    }
    return (
      <CoastalMapDashboard
        userRole={currentUser.role}
        onBack={() => navigate(getDashboardPath(currentUser.role))}
        onOpenReportReview={() => navigate("/moderator/reports")}
      />
    );
  }

  const moderatorRoles = [
    "MODERATOR",
    "ADMIN",
    "SUPER_ADMIN",
  ];

  const isModerator =
    moderatorRoles.includes(
      currentUser.role
    );

  if (
    currentUser.role === "SUPER_ADMIN" &&
    location.pathname === "/admin"
  ) {
    return (
      <SuperAdminDashboard
        user={currentUser}
        onLogout={handleLogout}
        onOpenModeratorDashboard={() => navigate("/moderator")}
        onOpenCoastalMap={() => navigate("/coastal-map")}
      />
    );
  }

  if (
    currentUser.role === "ADMIN" &&
    location.pathname === "/administrator"
  ) {
    return (
      <AdminDashboard
        user={currentUser}
        onLogout={handleLogout}
        onOpenModeratorDashboard={() => navigate("/moderator")}
        onOpenCoastalMap={() => navigate("/coastal-map")}
      />
    );
  }

  if (
    (location.pathname === "/moderator" ||
      location.pathname === "/moderator/reports") &&
    currentUser.role === "CITIZEN"
  ) {
    return (
      <div className="access-denied">
        <div className="access-denied-card">
          <div className="access-denied-icon">🔒</div>
          <h2>Access Denied</h2>
          <p>The moderator dashboard is available only to moderators and administrators.</p>
          <button className="logout-button" onClick={handleLogout}>
            Logout
          </button>
        </div>
      </div>
    );
  }

  if (currentUser.role === "CITIZEN") {
    return (
      <CitizenDashboard
        user={currentUser}
      />
    );
  }

  if (
    location.pathname === "/moderator/reports" &&
    currentUser.role === "AUTHORITY"
  ) {
    return (
      <ModeratorReportReview
        onBack={() => navigate("/coastal-map")}
        onLogout={handleLogout}
      />
    );
  }

  if (!isModerator) {
    return (
      <div className="access-denied">

        <div className="access-denied-card">

          <div className="access-denied-icon">
            🔒
          </div>

          <h2>
            Access Denied
          </h2>

          <p>
            The Moderator Dashboard is available
            only to moderators and administrators.
          </p>

          <div className="access-denied-user">

            <strong>
              {currentUser.email}
            </strong>

            <span>
              Role: {currentUser.role}
            </span>

          </div>

          <button
            className="logout-button"
            onClick={handleLogout}
          >
            Logout
          </button>

        </div>

      </div>
    );
  }

  if (location.pathname === "/moderator/reports") {
    return (
      <ModeratorReportReview
        onBack={() => navigate("/moderator")}
        onLogout={handleLogout}
      />
    );
  }

  /*
   * ============================================================
   * HELPER FUNCTIONS
   * ============================================================
   */

  function getSeverityClass(
    severity: string
  ) {
    return `severity severity-${severity.toLowerCase()}`;
  }

  function getStatusClass(
    status: EventStatus
  ) {
    return `status status-${status.toLowerCase()}`;
  }

  function getConfidenceClass(
    confidence: number
  ) {
    if (confidence >= 0.75) {
      return "confidence-high";
    }

    if (confidence >= 0.5) {
      return "confidence-medium";
    }

    return "confidence-low";
  }

  /*
   * ============================================================
   * MODERATOR DASHBOARD
   * ============================================================
   */

  return (
    <div className="app">

      {/* ======================================================
          SIDEBAR
          ====================================================== */}

      <aside className="sidebar">

        <div className="brand">

          <div className="brand-icon">
            🌊
          </div>

          <div>
            <h1>
              CoastalEye
            </h1>

            <span>
              Hazard Intelligence
            </span>
          </div>

        </div>

        <nav className="navigation">

          <button
            className={`nav-item ${activeTab === "dashboard"
              ? "active"
              : ""
              }`}
            onClick={() =>
              setActiveTab("dashboard")
            }
          >
            <span>
              ◉
            </span>

            Review Queue

            {statistics.detected +
              statistics.review >
              0 && (
                <small className="nav-count">
                  {statistics.detected +
                    statistics.review}
                </small>
              )}

          </button>

          <button
            className="nav-item"
            onClick={() => navigate("/moderator/reports")}
          >
            <span>▣</span>
            Citizen Reports
            <small className="nav-count subtle-count">Review</small>
          </button>

          <button
            className="nav-item"
            onClick={() => navigate("/coastal-map")}
          >
            <span>🌐</span>
            Coastal intelligence map
          </button>

          <button
            className={`nav-item ${activeTab === "hazards"
              ? "active"
              : ""
              }`}
            onClick={() =>
              setActiveTab("hazards")
            }
          >
            <span>
              ⚠
            </span>

            Hazard Events

            <small className="nav-count subtle-count">
              {events.length}
            </small>

          </button>

          <button
            className={`nav-item ${activeTab === "evidence"
              ? "active"
              : ""
              }`}
            onClick={() =>
              setActiveTab("evidence")
            }
          >
            <span>
              ◈
            </span>

            Evidence

            <small className="nav-count subtle-count">
              {events.filter(
                (event) =>
                  event.source_count > 0
              ).length}
            </small>

          </button>

          <button
            className={`nav-item ${activeTab === "verified"
              ? "active"
              : ""
              }`}
            onClick={() =>
              setActiveTab("verified")
            }
          >
            <span>
              ✓
            </span>

            Verified Events

            <small className="nav-count subtle-count">
              {statistics.verified}
            </small>

          </button>

        </nav>

        <div className="sidebar-bottom">

          <div className="system-status">

            <span className="online-dot"></span>

            <div>

              <strong>
                System Online
              </strong>

              <small>
                API Connected
              </small>

            </div>

          </div>

        </div>

      </aside>

      {/* ======================================================
          MAIN CONTENT
          ====================================================== */}

      <main className="main-content">

        {/* ====================================================
            TOPBAR
            ==================================================== */}

        <header className="topbar">

          <div>

            <p className="eyebrow">
              COASTAL HAZARD MONITORING
            </p>

            <h2>
              Moderator Dashboard
            </h2>

            <p className="topbar-subtitle">
              Review correlated coastal hazard
              intelligence and evidence.
            </p>

          </div>

          <div className="moderator-info">

            <div className="avatar">

              {currentUser.role ===
                "MODERATOR"
                ? "M"
                : currentUser.role ===
                  "ADMIN"
                  ? "A"
                  : "S"}

            </div>

            <div className="moderator-details">

              <strong>
                {currentUser.role}
              </strong>

              <span>
                {currentUser.email}
              </span>

            </div>

            {currentUser.role === "SUPER_ADMIN" && (
              <button
                className="logout-button"
                onClick={() => navigate("/admin")}
              >
                Super Admin Console
              </button>
            )}
            {currentUser.role === "ADMIN" && (
              <button
                className="logout-button"
                onClick={() => navigate("/administrator")}
              >
                Admin Operations
              </button>
            )}

            <button
              className="logout-button"
              onClick={handleLogout}
            >
              Logout
            </button>

          </div>

        </header>

        {/* ====================================================
            CONTENT
            ==================================================== */}

        <section className="content">

          {/* ERROR */}

          {error && (
            <div className="error-banner">

              <div className="banner-icon">
                !
              </div>

              <div className="banner-content">

                <strong>
                  API Error
                </strong>

                <span>
                  {error}
                </span>

              </div>

              <button
                onClick={() => {
                  setError(null);
                  loadEvents();
                }}
              >
                Retry
              </button>

            </div>
          )}

          {/* SUCCESS */}

          {successMessage && (
            <div className="success-banner">

              <div className="banner-icon">
                ✓
              </div>

              <div className="banner-content">

                <strong>
                  Action completed
                </strong>

                <span>
                  {successMessage}
                </span>

              </div>

              <button
                onClick={() =>
                  setSuccessMessage(null)
                }
              >
                ×
              </button>

            </div>
          )}

          {/* ==================================================
              STATISTICS
              ================================================== */}

          <div className="stats-grid">

            <StatCard
              title="Detected"
              value={statistics.detected}
              icon="⚠"
              description="Awaiting review"
            />

            <StatCard
              title="Under Review"
              value={statistics.review}
              icon="◷"
              description="Moderator attention"
            />

            <StatCard
              title="Verified"
              value={statistics.verified}
              icon="✓"
              description="Confirmed events"
            />

            <StatCard
              title="Rejected"
              value={statistics.rejected}
              icon="×"
              description="Marked invalid"
            />

          </div>

          {/* ==================================================
              EVENTS PANEL
              ================================================== */}

          <section className="events-panel">

            <div className="panel-header">

              <div>

                <div className="panel-title-row">

                  <span className="panel-indicator"></span>

                  <h3>
                    {tabTitle}
                  </h3>

                </div>

                <p>
                  {tabDescription}
                </p>

              </div>

              <div className="panel-controls">
                <label className="event-search">
                  <span aria-hidden="true">⌕</span>
                  <input
                    type="search"
                    value={eventSearch}
                    onChange={(event) =>
                      setEventSearch(event.target.value)
                    }
                    placeholder="Search events"
                    aria-label="Search hazard events"
                  />
                  {eventSearch && (
                    <button
                      type="button"
                      onClick={() => setEventSearch("")}
                      aria-label="Clear event search"
                    >
                      ×
                    </button>
                  )}
                </label>
                <button
                  className="refresh-button"
                  onClick={loadEvents}
                  disabled={loading}
                >
                  {loading
                    ? "↻ Loading..."
                    : "↻ Refresh"}
                </button>
              </div>

            </div>

            {/* LOADING */}

            {loading ? (

              <div className="empty-state">

                <div className="spinner"></div>

                <h3>
                  Loading hazard intelligence
                </h3>

                <p>
                  Retrieving the latest correlated
                  events from CoastalEye.
                </p>

              </div>

            ) : displayedEvents.length ===
              0 ? (

              /* EMPTY STATE */

              <div className="empty-state">

                <div className="empty-icon">

                  {activeTab === "evidence"
                    ? "◈"
                    : activeTab === "verified"
                      ? "✓"
                      : activeTab === "dashboard"
                        ? "✓"
                        : "◌"}

                </div>

                <h3>

                  {activeTab === "verified"
                    ? "No verified events"
                    : activeTab === "evidence"
                      ? "No evidence available"
                      : activeTab === "dashboard"
                        ? "Review queue is clear"
                        : "No hazard events"}

                </h3>

                <p>

                  {eventSearch.trim()
                    ? `No events match “${eventSearch.trim()}”. Try another search.`
                    : activeTab === "verified"
                    ? "No hazard events have been verified yet."
                    : activeTab === "evidence"
                      ? "No evidence sources have been collected yet."
                      : activeTab === "dashboard"
                        ? "There are currently no events waiting for moderator review."
                        : "No correlated hazard events have been detected yet."}

                </p>

              </div>

            ) : (

              /* EVENT LIST */

              <div className="event-list">

                {displayedEvents.map(
                  (event) => (

                    <button
                      key={event.id}
                      className="event-row"
                      onClick={() =>
                        openEvent(event.id)
                      }
                    >

                      {/* HAZARD ICON */}

                      <div className="hazard-icon">

                        {getHazardIcon(
                          event.hazard_type
                        )}

                      </div>

                      {/* EVENT INFORMATION */}

                      <div className="event-main">

                        <div className="event-title-row">

                          <strong>
                            {event.title}
                          </strong>

                          <span className="event-id">
                            #{event.id}
                          </span>

                        </div>

                        <span className="event-location">
                          <span className="location-marker">
                            ●
                          </span>

                          {event.location_name ||
                            `${event.latitude.toFixed(
                              3
                            )}, ${event.longitude.toFixed(
                              3
                            )}`}
                        </span>

                      </div>

                      {/* SEVERITY */}

                      <div className="event-severity">

                        <span
                          className={getSeverityClass(
                            event.severity
                          )}
                        >
                          {event.severity}
                        </span>

                      </div>

                      {/* CONFIDENCE */}

                      <div className="event-confidence">

                        <div className="confidence-header">

                          <strong
                            className={getConfidenceClass(
                              event.confidence_score
                            )}
                          >
                            {Math.round(
                              event.confidence_score *
                              100
                            )}
                            %
                          </strong>

                          <span>
                            confidence
                          </span>

                        </div>

                        <div className="confidence-bar">

                          <div
                            className={`confidence-fill ${getConfidenceClass(
                              event.confidence_score
                            )}`}
                            style={{
                              width: `${Math.min(
                                100,
                                Math.round(
                                  event.confidence_score *
                                  100
                                )
                              )}%`,
                            }}
                          />

                        </div>

                      </div>

                      {/* SOURCES */}

                      <div className="event-sources">

                        <strong>
                          {event.source_count}
                        </strong>

                        <span>
                          {event.source_count === 1
                            ? "source"
                            : "sources"}
                        </span>

                      </div>

                      {/* STATUS */}

                      <div>

                        <span
                          className={getStatusClass(
                            event.status
                          )}
                        >
                          {formatStatus(
                            event.status
                          )}
                        </span>

                      </div>

                      {/* ARROW */}

                      <div className="arrow">
                        →
                      </div>

                    </button>
                  )
                )}

              </div>
            )}

          </section>

        </section>

      </main>

      {/* ======================================================
          EVENT DETAIL DRAWER
          ====================================================== */}

      {selectedEvent && (

        <div
          className="overlay"
          onClick={() =>
            !actionLoading &&
            setSelectedEvent(null)
          }
        >

          <aside
            className="detail-panel"
            onClick={(event) =>
              event.stopPropagation()
            }
          >

            {/* DETAIL HEADER */}

            <div className="detail-header">

              <div>

                <span className="detail-label">
                  CORRELATED EVENT #
                  {selectedEvent.id}
                </span>

                <h2>
                  {selectedEvent.title}
                </h2>

              </div>

              <button
                className="close-button"
                onClick={() =>
                  !actionLoading &&
                  setSelectedEvent(null)
                }
                disabled={actionLoading}
              >
                ×
              </button>

            </div>

            {detailLoading ? (

              <div className="empty-state">

                <div className="spinner"></div>

                Loading details...

              </div>

            ) : (

              <>

                {/* ==========================================
                    EVENT SUMMARY
                    ========================================== */}

                <div className="detail-summary">

                  <div>

                    <span>
                      Hazard
                    </span>

                    <strong>
                      {formatHazardType(
                        selectedEvent.hazard_type
                      )}
                    </strong>

                  </div>

                  <div>

                    <span>
                      Severity
                    </span>

                    <strong
                      className={getSeverityClass(
                        selectedEvent.severity
                      )}
                    >
                      {selectedEvent.severity}
                    </strong>

                  </div>

                  <div>

                    <span>
                      Confidence
                    </span>

                    <strong
                      className={getConfidenceClass(
                        selectedEvent.confidence_score
                      )}
                    >
                      {Math.round(
                        selectedEvent.confidence_score *
                        100
                      )}
                      %
                    </strong>

                  </div>

                  <div>

                    <span>
                      Sources
                    </span>

                    <strong>
                      {selectedEvent.source_count}
                    </strong>

                  </div>

                  <div>

                    <span>
                      Status
                    </span>

                    <strong
                      className={getStatusClass(
                        selectedEvent.status
                      )}
                    >
                      {formatStatus(
                        selectedEvent.status
                      )}
                    </strong>

                  </div>

                </div>

                {/* ==========================================
                    CONFIDENCE OVERVIEW
                    ========================================== */}

                <div className="event-confidence-overview">

                  <div className="confidence-overview-header">

                    <div>

                      <span>
                        Evidence Confidence
                      </span>

                      <strong
                        className={getConfidenceClass(
                          selectedEvent.confidence_score
                        )}
                      >
                        {Math.round(
                          selectedEvent.confidence_score *
                          100
                        )}
                        %
                      </strong>

                    </div>

                    <span className="confidence-overview-label">
                      {selectedEvent.source_count}{" "}
                      {selectedEvent.source_count === 1
                        ? "evidence source"
                        : "evidence sources"}
                    </span>

                  </div>

                  <div className="confidence-bar large">

                    <div
                      className={`confidence-fill ${getConfidenceClass(
                        selectedEvent.confidence_score
                      )}`}
                      style={{
                        width: `${Math.min(
                          100,
                          Math.round(
                            selectedEvent.confidence_score *
                            100
                          )
                        )}%`,
                      }}
                    />

                  </div>

                  <p>
                    This backend evidence-support score
                    summarizes source confidence and
                    source-type diversity. It is not
                    proof that a hazard is genuine.
                  </p>

                </div>

                {/* ==========================================
                    LOCATION
                    ========================================== */}

                <div className="detail-section">

                  <h3>
                    Location
                  </h3>

                  <div className="location-box">

                    <div className="location-box-icon">
                      ●
                    </div>

                    <div>

                      <strong>
                        {selectedEvent.location_name ||
                          "Unknown location"}
                      </strong>

                      <span>
                        {selectedEvent.latitude.toFixed(
                          5
                        )}
                        {" , "}
                        {selectedEvent.longitude.toFixed(
                          5
                        )}
                      </span>

                    </div>

                  </div>

                </div>

                {/* ==========================================
                    DESCRIPTION
                    ========================================== */}

                <div className="detail-section">

                  <h3>
                    Description
                  </h3>

                  <p className="description">

                    {selectedEvent.description ||
                      "No description available."}

                  </p>

                </div>

                {/* ==========================================
                    EVIDENCE ANALYSIS
                    ========================================== */}

                <div className="detail-section">

                  <div className="section-title-row">

                    <div>

                      <h3>
                        Evidence Analysis
                      </h3>

                      <p className="section-subtitle">
                        How the event confidence was calculated
                      </p>

                    </div>

                    <span>
                      {selectedEvent.sources.length} sources
                    </span>

                  </div>

                  {selectedEvent.sources.length === 0 ? (

                    <p className="muted">
                      No evidence is available for analysis.
                    </p>

                  ) : (

                    (() => {
                      const sources =
                        selectedEvent.sources;

                      const strongestConfidence =
                        Math.max(
                          ...sources.map(
                            (source) =>
                              source.confidence_score
                          )
                        );

                      const sourceTypes = new Set(
                        sources.map(
                          (source) =>
                            source.source_type
                        )
                      );

                      const diversityBonus =
                        Math.min(
                          0.10,
                          Math.max(
                            0,
                            sourceTypes.size - 1
                          ) * 0.05
                        );

                      const hazardReports =
                        sources.filter(
                          (source) =>
                            source.source_type ===
                            "HAZARD_REPORT"
                        ).length;

                      const socialMedia =
                        sources.filter(
                          (source) =>
                            source.source_type ===
                            "SOCIAL_MEDIA"
                        ).length;

                      return (
                        <div className="evidence-analysis">

                          <div className="analysis-grid">

                            <div className="analysis-card">

                              <span>
                                Total Sources
                              </span>

                              <strong>
                                {sources.length}
                              </strong>

                              <small>
                                Correlated evidence
                              </small>

                            </div>

                            <div className="analysis-card">

                              <span>
                                Hazard Reports
                              </span>

                              <strong>
                                {hazardReports}
                              </strong>

                              <small>
                                Citizen evidence
                              </small>

                            </div>

                            <div className="analysis-card">

                              <span>
                                Social Media
                              </span>

                              <strong>
                                {socialMedia}
                              </strong>

                              <small>
                                Public signals
                              </small>

                            </div>

                            <div className="analysis-card">

                              <span>
                                Source Types
                              </span>

                              <strong>
                                {sourceTypes.size}
                              </strong>

                              <small>
                                Independent categories
                              </small>

                            </div>

                          </div>

                          <div className="confidence-breakdown">

                            <div className="breakdown-row">

                              <div>

                                <span>
                                  Strongest evidence score
                                </span>

                                <small>
                                  Highest evidence confidence
                                </small>

                              </div>

                              <strong>
                                {Math.round(
                                  strongestConfidence *
                                  100
                                )}
                                %
                              </strong>

                            </div>

                            <div className="breakdown-row">

                              <div>

                                <span>
                                  Source diversity bonus
                                </span>

                                <small>
                                  5% per additional source type,
                                  capped at 10%
                                </small>

                              </div>

                              <strong>
                                +{Math.round(
                                  diversityBonus *
                                  100
                                )}
                                %
                              </strong>

                            </div>

                            <div className="breakdown-row total">

                              <div>

                                <span>
                                  Backend evidence-support score
                                </span>

                                <small>
                                  Not proof that a hazard is genuine
                                </small>

                              </div>

                              <strong
                                className={getConfidenceClass(
                                  selectedEvent.confidence_score
                                )}
                              >
                                {Math.round(
                                  selectedEvent.confidence_score *
                                  100
                                )}
                                %
                              </strong>

                            </div>

                          </div>

                          <div className="evidence-explanation">

                            <div className="explanation-icon">
                              ✓
                            </div>

                            <div>

                              <strong>
                                Why this confidence?
                              </strong>

                              <p>
                                This score summarizes evidence
                                support. Review evidence quality
                                directly; AI confidence and
                                source count do not confirm a
                                hazard on their own.
                              </p>

                            </div>

                          </div>

                        </div>
                      );
                    })()

                  )}

                </div>

                {/* ==========================================
                    EVIDENCE SOURCES
                    ========================================== */}

                <div className="detail-section">

                  <div className="section-title-row">

                    <h3>
                      Evidence Sources
                    </h3>

                    <span>
                      {
                        selectedEvent.sources
                          .length
                      }
                    </span>

                  </div>

                  <div className="source-list">

                    {selectedEvent.sources
                      .length === 0 ? (

                      <p className="muted">
                        No evidence sources attached.
                      </p>

                    ) : (

                      selectedEvent.sources.map(
                        (source) => (

                          <div
                            className="source-card"
                            key={source.id}
                          >

                            <div className="source-icon">

                              {source.source_type ===
                                "SOCIAL_MEDIA"
                                ? "◉"
                                : "▣"}

                            </div>

                            <div className="source-content">

                              <div className="source-title-row">

                                <strong>
                                  {formatSourceType(
                                    source.source_type
                                  )}
                                </strong>

                                <span
                                  className={`source-badge ${source.source_type ===
                                    "SOCIAL_MEDIA"
                                    ? "social"
                                    : "report"
                                    }`}
                                >
                                  {source.source_type ===
                                    "SOCIAL_MEDIA"
                                    ? "SOCIAL"
                                    : "REPORT"}
                                </span>

                              </div>

                              <span>
                                Source #
                                {source.source_id}
                              </span>

                              {source.evidence_note && (
                                <p>
                                  {
                                    source.evidence_note
                                  }
                                </p>
                              )}

                              {source.media &&
                                source.media.length > 0 && (
                                  <div
                                    style={{
                                      marginTop: "14px",
                                      display: "grid",
                                      gridTemplateColumns:
                                        "repeat(auto-fit, minmax(220px, 1fr))",
                                      gap: "12px",
                                    }}
                                  >
                                    {source.media.map(
                                      (media) => {
                                        const mediaUrl =
                                          getMediaUrl(
                                            media.media_url
                                          );

                                        const isVideo =
                                          media.media_type
                                            .toLowerCase()
                                            .startsWith(
                                              "video"
                                            );

                                        return (
                                          <div
                                            key={media.id}
                                            style={{
                                              border:
                                                "1px solid rgba(15, 23, 42, 0.12)",
                                              borderRadius:
                                                "12px",
                                              overflow:
                                                "hidden",
                                              background:
                                                "#f8fafc",
                                            }}
                                          >
                                            {isVideo ? (
                                              <video
                                                src={mediaUrl}
                                                controls
                                                preload="metadata"
                                                style={{
                                                  display:
                                                    "block",
                                                  width: "100%",
                                                  maxHeight:
                                                    "320px",
                                                  objectFit:
                                                    "cover",
                                                  background:
                                                    "#000",
                                                }}
                                              />
                                            ) : (
                                              <a
                                                href={mediaUrl}
                                                target="_blank"
                                                rel="noopener noreferrer"
                                                style={{
                                                  display:
                                                    "block",
                                                }}
                                              >
                                                <img
                                                  src={mediaUrl}
                                                  alt={`Evidence from report #${source.source_id}`}
                                                  style={{
                                                    display:
                                                      "block",
                                                    width:
                                                      "100%",
                                                    maxHeight:
                                                      "320px",
                                                    objectFit:
                                                      "cover",
                                                  }}
                                                />
                                              </a>
                                            )}

                                            <div
                                              style={{
                                                display:
                                                  "flex",
                                                justifyContent:
                                                  "space-between",
                                                alignItems:
                                                  "center",
                                                gap: "8px",
                                                padding:
                                                  "8px 10px",
                                                fontSize:
                                                  "12px",
                                              }}
                                            >
                                              <span>
                                                {isVideo
                                                  ? "Video evidence"
                                                  : "Photo evidence"}
                                              </span>

                                              {media.is_duplicate && (
                                                <span
                                                  style={{
                                                    fontWeight:
                                                      600,
                                                  }}
                                                >
                                                  Duplicate detected
                                                </span>
                                              )}
                                            </div>
                                          </div>
                                        );
                                      }
                                    )}
                                  </div>
                                )}

                            </div>

                            <div className="source-confidence">

                              {Math.round(
                                source.confidence_score *
                                100
                              )}
                              %

                            </div>

                          </div>
                        )
                      )
                    )}

                  </div>

                </div>

                {/* ==========================================
                    MODERATION
                    ========================================== */}

                {selectedEvent.status !==
                  "VERIFIED" &&
                  selectedEvent.status !==
                  "REJECTED" && (

                    <div className="moderation-section">

                      <div className="moderation-header">

                        <div>

                          <h3>
                            Moderator Decision
                          </h3>

                          <p className="moderation-help">
                            Review the evidence before
                            making the final decision.
                          </p>

                        </div>

                        <span className="moderation-badge">
                          ACTION REQUIRED
                        </span>

                      </div>

                      <div className="workflow">

                        <div
                          className={`workflow-step ${selectedEvent.status ===
                            "DETECTED"
                            ? "current"
                            : "complete"
                            }`}
                        >

                          <span>
                            1
                          </span>

                          <div>
                            <strong>
                              Detected
                            </strong>

                            <small>
                              Automated detection
                            </small>
                          </div>

                        </div>

                        <div className="workflow-line"></div>

                        <div
                          className={`workflow-step ${selectedEvent.status ===
                            "UNDER_REVIEW"
                            ? "current"
                            : ""
                            }`}
                        >

                          <span>
                            2
                          </span>

                          <div>
                            <strong>
                              Under Review
                            </strong>

                            <small>
                              Moderator analysis
                            </small>
                          </div>

                        </div>

                        <div className="workflow-line"></div>

                        <div className="workflow-step">

                          <span>
                            3
                          </span>

                          <div>
                            <strong>
                              Final Decision
                            </strong>

                            <small>
                              Verify or reject
                            </small>
                          </div>

                        </div>

                      </div>

                      <textarea
                        value={notes}
                        onChange={(event) =>
                          setNotes(
                            event.target.value
                          )
                        }
                        placeholder="Add moderator notes or reasoning..."
                        disabled={actionLoading}
                      />

                      {/* ====================================
                          DETECTED → UNDER REVIEW
                          ==================================== */}

                      {selectedEvent.status ===
                        "DETECTED" && (

                          <button
                            className="review-button"
                            onClick={handleReview}
                            disabled={
                              actionLoading
                            }
                          >
                            {actionLoading
                              ? "Processing..."
                              : "◷ Start Review"}
                          </button>
                        )}

                      {/* ====================================
                          FINAL DECISION
                          ==================================== */}

                      <div className="action-buttons">

                        <button
                          className="reject-button"
                          onClick={handleReject}
                          disabled={
                            actionLoading
                          }
                        >
                          {actionLoading
                            ? "Processing..."
                            : "✕ Reject Event"}
                        </button>

                        <button
                          className="verify-button"
                          onClick={handleVerify}
                          disabled={
                            actionLoading
                          }
                        >
                          {actionLoading
                            ? "Processing..."
                            : "✓ Verify Event"}
                        </button>

                      </div>

                    </div>
                  )}

                {/* ==========================================
                    FINAL STATUS MESSAGE
                    ========================================== */}

                {selectedEvent.status ===
                  "VERIFIED" && (

                    <div className="decision-status verified-decision">

                      <div className="decision-status-icon">
                        ✓
                      </div>

                      <div>

                        <strong>
                          Event Verified
                        </strong>

                        <p>
                          This hazard event has
                          been confirmed by a
                          moderator.
                        </p>

                      </div>

                    </div>
                  )}

                {selectedEvent.status ===
                  "REJECTED" && (

                    <div className="decision-status rejected-decision">

                      <div className="decision-status-icon">
                        ✕
                      </div>

                      <div>

                        <strong>
                          Event Rejected
                        </strong>

                        <p>
                          This hazard event has
                          been rejected by a
                          moderator.
                        </p>

                      </div>

                    </div>
                  )}

              </>
            )}

          </aside>

        </div>
      )}

    </div>
  );
}

/*
 * ============================================================
 * STAT CARD
 * ============================================================
 */

function StatCard({
  title,
  value,
  icon,
  description,
}: {
  title: string;
  value: number;
  icon: string;
  description: string;
}) {
  return (
    <div className="stat-card">

      <div className="stat-icon">
        {icon}
      </div>

      <div className="stat-content">

        <span>
          {title}
        </span>

        <strong>
          {value}
        </strong>

        <small>
          {description}
        </small>

      </div>

    </div>
  );
}

/*
 * ============================================================
 * HAZARD ICON
 * ============================================================
 */

function getHazardIcon(
  type: string
) {
  switch (type) {
    case "CYCLONE":
      return "🌀";

    case "COASTAL_FLOOD":
      return "🌊";

    case "HIGH_WAVE":
      return "〰";

    case "STORM_SURGE":
      return "🌊";

    case "TSUNAMI":
      return "🌊";

    case "EROSION":
      return "⛰";

    default:
      return "⚠";
  }
}

/*
 * ============================================================
 * HAZARD TYPE FORMATTER
 * ============================================================
 */

function formatHazardType(
  type: string
) {
  return type
    .replaceAll("_", " ")
    .toLowerCase()
    .replace(
      /\b\w/g,
      (letter) =>
        letter.toUpperCase()
    );
}

/*
 * ============================================================
 * STATUS FORMATTER
 * ============================================================
 */

function formatStatus(
  status: string
) {
  return status
    .replaceAll("_", " ")
    .toLowerCase()
    .replace(
      /\b\w/g,
      (letter) =>
        letter.toUpperCase()
    );
}

/*
 * ============================================================
 * SOURCE TYPE FORMATTER
 * ============================================================
 */

function formatSourceType(
  type: string
) {
  return type
    .replaceAll("_", " ")
    .toLowerCase()
    .replace(
      /\b\w/g,
      (letter) =>
        letter.toUpperCase()
    );
}

export default App;