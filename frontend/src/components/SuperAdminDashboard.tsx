import { useCallback, useEffect, useMemo, useState } from "react";
import {
    getAdminAuditLogs,
    getAdminConfiguration,
    getAdminUsers,
    getSystemHealth,
    updateAdminUserRole,
    updateAdminUserStatus,
    type AdminAssignableRole,
    type AdminAuditLog,
    type AdminConfiguration,
    type AdminUser,
    type StoredUser,
    type SystemHealth,
} from "../services/api";
import "./SuperAdminDashboard.css";

type AdminSection = "users" | "audit" | "system";

const ASSIGNABLE_ROLES: AdminAssignableRole[] = [
    "CITIZEN",
    "MODERATOR",
    "AUTHORITY",
    "ADMIN",
    "SUPER_ADMIN",
];
const PAGE_SIZE = 100;
const AUDIT_PAGE_SIZE = 50;

interface SuperAdminDashboardProps {
    user: StoredUser;
    onLogout: () => void;
    onOpenModeratorDashboard: () => void;
    onOpenCoastalMap?: () => void;
}

function getErrorMessage(error: unknown, fallback: string): string {
    return error instanceof Error ? error.message : fallback;
}

export default function SuperAdminDashboard({
    user,
    onLogout,
    onOpenModeratorDashboard,
    onOpenCoastalMap,
}: SuperAdminDashboardProps) {
    const [section, setSection] = useState<AdminSection>("users");
    const [users, setUsers] = useState<AdminUser[]>([]);
    const [auditLogs, setAuditLogs] = useState<AdminAuditLog[]>([]);
    const [userPage, setUserPage] = useState(0);
    const [hasNextUserPage, setHasNextUserPage] = useState(false);
    const [auditOffset, setAuditOffset] = useState(0);
    const [hasMoreAudit, setHasMoreAudit] = useState(false);
    const [configuration, setConfiguration] =
        useState<AdminConfiguration | null>(null);
    const [health, setHealth] = useState<SystemHealth | null>(null);
    const [roleDrafts, setRoleDrafts] =
        useState<Record<number, string>>({});
    const [search, setSearch] = useState("");
    const [isLoading, setIsLoading] = useState(true);
    const [busyUserId, setBusyUserId] = useState<number | null>(null);
    const [error, setError] = useState<string | null>(null);
    const [notice, setNotice] = useState<string | null>(null);

    const loadUsers = useCallback(async (page = userPage) => {
        try {
            const data = await getAdminUsers(page * PAGE_SIZE, PAGE_SIZE);
            setUsers(data);
            setUserPage(page);
            setHasNextUserPage(data.length === PAGE_SIZE);
        } catch (loadError) {
            setError(getErrorMessage(loadError, "Unable to load accounts."));
        } finally {
            setIsLoading(false);
        }
    }, [userPage]);

    const loadAudit = useCallback(async (offset = 0, append = false) => {
        try {
            const data = await getAdminAuditLogs(offset, AUDIT_PAGE_SIZE);
            setAuditLogs((current) => append ? [...current, ...data] : data);
            setAuditOffset(offset + data.length);
            setHasMoreAudit(data.length === AUDIT_PAGE_SIZE);
        } catch (loadError) {
            setError(getErrorMessage(loadError, "Unable to load audit history."));
        } finally {
            setIsLoading(false);
        }
    }, []);

    const loadSystem = useCallback(async () => {
        try {
            const [nextHealth, nextConfiguration] = await Promise.all([
                getSystemHealth(),
                getAdminConfiguration(),
            ]);
            setHealth(nextHealth);
            setConfiguration(nextConfiguration);
        } catch (loadError) {
            setError(getErrorMessage(loadError, "Unable to load system details."));
        } finally {
            setIsLoading(false);
        }
    }, []);

    useEffect(() => {
        let isCurrent = true;
        getAdminUsers(0, PAGE_SIZE)
            .then((data) => {
                if (isCurrent) {
                    setUsers(data);
                    setHasNextUserPage(data.length === PAGE_SIZE);
                }
            })
            .catch((loadError: unknown) => {
                if (isCurrent) {
                    setError(getErrorMessage(loadError, "Unable to load accounts."));
                }
            })
            .finally(() => {
                if (isCurrent) {
                    setIsLoading(false);
                }
            });

        return () => {
            isCurrent = false;
        };
    }, []);

    function openSection(nextSection: AdminSection) {
        setSection(nextSection);
        setIsLoading(true);
        setError(null);
        setNotice(null);
        if (nextSection === "users") {
            void loadUsers();
        } else if (nextSection === "audit") {
            setAuditLogs([]);
            void loadAudit(0);
        } else {
            void loadSystem();
        }
    }

    function refreshCurrentSection() {
        setIsLoading(true);
        setError(null);
        setNotice(null);
        if (section === "users") {
            void loadUsers();
        } else if (section === "audit") {
            setAuditLogs([]);
            void loadAudit(0);
        } else {
            void loadSystem();
        }
    }

    const filteredUsers = useMemo(() => {
        const query = search.trim().toLowerCase();
        if (!query) {
            return users;
        }
        return users.filter((account) =>
            [
                account.email,
                account.full_name ?? "",
                account.role,
                String(account.id),
            ].some((value) => value.toLowerCase().includes(query)),
        );
    }, [search, users]);

    async function saveRole(account: AdminUser) {
        const value = roleDrafts[account.id];
        if (!value || account.id === user.user_id) {
            return;
        }
        if (!ASSIGNABLE_ROLES.includes(value as AdminAssignableRole)) {
            setError("Choose one of the supported roles.");
            return;
        }

        setBusyUserId(account.id);
        setError(null);
        setNotice(null);
        try {
            const updated = await updateAdminUserRole(
                account.id,
                value as AdminAssignableRole,
            );
            setUsers((current) =>
                current.map((item) => item.id === updated.id ? updated : item),
            );
            setRoleDrafts((current) => {
                const next = { ...current };
                delete next[account.id];
                return next;
            });
            setNotice(`Updated ${updated.email} to ${updated.role}.`);
        } catch (updateError) {
            setError(getErrorMessage(updateError, "Unable to update account role."));
        } finally {
            setBusyUserId(null);
        }
    }

    async function toggleStatus(account: AdminUser) {
        if (account.id === user.user_id) {
            return;
        }
        const nextStatus = !account.is_active;
        const action = nextStatus ? "activate" : "deactivate";
        if (!window.confirm(`Are you sure you want to ${action} ${account.email}?`)) {
            return;
        }

        setBusyUserId(account.id);
        setError(null);
        setNotice(null);
        try {
            const updated = await updateAdminUserStatus(
                account.id,
                nextStatus,
            );
            setUsers((current) =>
                current.map((item) => item.id === updated.id ? updated : item),
            );
            setNotice(`${updated.email} is now ${updated.is_active ? "active" : "inactive"}.`);
        } catch (updateError) {
            setError(getErrorMessage(updateError, "Unable to update account status."));
        } finally {
            setBusyUserId(null);
        }
    }

    const activeUsers = users.filter((account) => account.is_active).length;
    const moderatorCount = users.filter(
        (account) => account.role === "MODERATOR",
    ).length;
    const authorityCount = users.filter(
        (account) => account.role === "AUTHORITY",
    ).length;

    return (
        <div className="super-admin-shell">
            <aside className="super-admin-sidebar">
                <div className="super-admin-brand">
                    <span className="super-admin-brand-icon">C</span>
                    <div>
                        <strong>CoastalEye</strong>
                        <small>System administration</small>
                    </div>
                </div>

                <nav aria-label="Super Admin sections">
                    <button
                        className={section === "users" ? "selected" : ""}
                        onClick={() => openSection("users")}
                    >
                        <span>♙</span> Accounts &amp; roles
                    </button>
                    <button
                        className={section === "audit" ? "selected" : ""}
                        onClick={() => openSection("audit")}
                    >
                        <span>▤</span> Audit history
                    </button>
                    <button
                        className={section === "system" ? "selected" : ""}
                        onClick={() => openSection("system")}
                    >
                        <span>⚙</span> System status
                    </button>
                    <button
                        className="moderator-link"
                        onClick={onOpenModeratorDashboard}
                    >
                        <span>◉</span> Hazard review
                    </button>
                    {onOpenCoastalMap && (
                        <button
                            className="moderator-link"
                            onClick={onOpenCoastalMap}
                        >
                            <span>◎</span> Coastal intelligence map
                        </button>
                    )}
                </nav>

                <div className="super-admin-sidebar-footer">
                    <span className="online-dot" />
                    <div>
                        <strong>Administration access</strong>
                        <small>Restricted to Super Admin</small>
                    </div>
                </div>
            </aside>

            <main className="super-admin-main">
                <header className="super-admin-header">
                    <div>
                        <p className="super-admin-eyebrow">COASTAL HAZARD MONITORING</p>
                        <h1>Super Admin Console</h1>
                        <p>Manage trusted operators, account access, and system status.</p>
                    </div>
                    <div className="super-admin-identity">
                        <span className="super-admin-role-badge">SUPER_ADMIN</span>
                        <span>{user.email}</span>
                        <button onClick={onLogout}>Log out</button>
                    </div>
                </header>

                <section className="super-admin-content">
                    {error && <div className="super-admin-alert error" role="alert">{error}</div>}
                    {notice && <div className="super-admin-alert success" role="status">{notice}</div>}

                    {section === "users" && (
                        <>
                            <div className="super-admin-stats">
                                <article>
                                    <span>Accounts on this page</span>
                                    <strong>{users.length}</strong>
                                </article>
                                <article>
                                    <span>Active</span>
                                    <strong>{activeUsers}</strong>
                                </article>
                                <article>
                                    <span>Moderators</span>
                                    <strong>{moderatorCount}</strong>
                                </article>
                                <article>
                                    <span>Authorities</span>
                                    <strong>{authorityCount}</strong>
                                </article>
                            </div>

                            <section className="super-admin-panel">
                                <div className="super-admin-panel-heading">
                                    <div>
                                        <h2>Accounts &amp; trusted roles</h2>
                                        <p>Assign operational roles or disable compromised accounts.</p>
                                    </div>
                                    <div className="super-admin-tools">
                                        <input
                                            aria-label="Search accounts"
                                            placeholder="Search email, name, role, or ID"
                                            value={search}
                                            onChange={(event) => setSearch(event.target.value)}
                                        />
                                        <button onClick={refreshCurrentSection} disabled={isLoading}>
                                            Refresh
                                        </button>
                                    </div>
                                </div>

                                {isLoading ? (
                                    <p className="super-admin-empty">Loading accounts…</p>
                                ) : filteredUsers.length === 0 ? (
                                    <p className="super-admin-empty">No accounts match your search.</p>
                                ) : (
                                    <div className="super-admin-table-wrap">
                                        <table className="super-admin-table">
                                            <thead>
                                                <tr>
                                                    <th>Account</th>
                                                    <th>Role</th>
                                                    <th>Status</th>
                                                    <th>Created</th>
                                                    <th>Actions</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                                {filteredUsers.map((account) => {
                                                    const roleValue = roleDrafts[account.id] ?? account.role;
                                                    const isSelf = account.id === user.user_id;
                                                    return (
                                                        <tr key={account.id}>
                                                            <td>
                                                                <strong>{account.full_name || "Unnamed account"}</strong>
                                                                <small>{account.email} · ID {account.id}</small>
                                                            </td>
                                                            <td>
                                                                <select
                                                                    aria-label={`Role for ${account.email}`}
                                                                    value={roleValue}
                                                                    disabled={isSelf || busyUserId === account.id}
                                                                    onChange={(event) => setRoleDrafts((current) => ({
                                                                        ...current,
                                                                        [account.id]: event.target.value,
                                                                    }))}
                                                                >
                                                                    {!ASSIGNABLE_ROLES.includes(
                                                                        account.role as AdminAssignableRole,
                                                                    ) && (
                                                                        <option value={account.role} disabled>
                                                                            {account.role} (legacy)
                                                                        </option>
                                                                    )}
                                                                    {ASSIGNABLE_ROLES.map((role) => (
                                                                        <option key={role} value={role}>{role}</option>
                                                                    ))}
                                                                </select>
                                                            </td>
                                                            <td>
                                                                <span className={`account-status ${account.is_active ? "active" : "inactive"}`}>
                                                                    {account.is_active ? "Active" : "Disabled"}
                                                                </span>
                                                            </td>
                                                            <td>{new Date(account.created_at).toLocaleDateString()}</td>
                                                            <td>
                                                                <div className="account-actions">
                                                                    <button
                                                                        className="save-role-button"
                                                                        disabled={
                                                                            isSelf ||
                                                                            busyUserId === account.id ||
                                                                            !roleDrafts[account.id] ||
                                                                            roleDrafts[account.id] === account.role
                                                                        }
                                                                        onClick={() => void saveRole(account)}
                                                                    >
                                                                        Save role
                                                                    </button>
                                                                    <button
                                                                        className={account.is_active ? "disable-user-button" : "enable-user-button"}
                                                                        disabled={isSelf || busyUserId === account.id}
                                                                        onClick={() => void toggleStatus(account)}
                                                                    >
                                                                        {account.is_active ? "Deactivate" : "Activate"}
                                                                    </button>
                                                                </div>
                                                            </td>
                                                        </tr>
                                                    );
                                                })}
                                            </tbody>
                                        </table>
                                    </div>
                                )}
                                {!isLoading && (users.length > 0 || userPage > 0) && (
                                    <div className="super-admin-pagination">
                                        <span>Page {userPage + 1}</span>
                                        <div>
                                            <button
                                                disabled={userPage === 0 || isLoading}
                                                onClick={() => {
                                                    setIsLoading(true);
                                                    setError(null);
                                                    void loadUsers(userPage - 1);
                                                }}
                                            >
                                                Previous
                                            </button>
                                            <button
                                                disabled={!hasNextUserPage || isLoading}
                                                onClick={() => {
                                                    setIsLoading(true);
                                                    setError(null);
                                                    void loadUsers(userPage + 1);
                                                }}
                                            >
                                                Next
                                            </button>
                                        </div>
                                    </div>
                                )}
                                <p className="super-admin-footnote">
                                    Existing FISHERMAN and VOLUNTEER accounts remain visible as legacy roles, but cannot be newly assigned.
                                </p>
                            </section>
                        </>
                    )}

                    {section === "audit" && (
                        <section className="super-admin-panel">
                            <div className="super-admin-panel-heading">
                                <div>
                                    <h2>Audit history</h2>
                                    <p>Recent account, role, and operational changes.</p>
                                </div>
                                <button onClick={refreshCurrentSection} disabled={isLoading}>
                                    Refresh
                                </button>
                            </div>
                            {isLoading ? (
                                <p className="super-admin-empty">Loading audit history…</p>
                            ) : auditLogs.length === 0 ? (
                                <p className="super-admin-empty">No audit entries are available.</p>
                            ) : (
                                <div className="super-admin-table-wrap">
                                    <table className="super-admin-table audit-table">
                                        <thead>
                                            <tr>
                                                <th>Time</th>
                                                <th>Action</th>
                                                <th>Actor ID</th>
                                                <th>Target</th>
                                                <th>Change</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {auditLogs.map((entry) => (
                                                <tr key={entry.id}>
                                                    <td>{new Date(entry.created_at).toLocaleString()}</td>
                                                    <td><strong>{entry.action}</strong></td>
                                                    <td>{entry.actor_user_id ?? "System"}</td>
                                                    <td>{entry.target_entity} #{entry.entity_id}</td>
                                                    <td>
                                                        {entry.previous_state_json ?? "—"}
                                                        {" → "}
                                                        {entry.new_state_json ?? "—"}
                                                    </td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                            )}
                            {!isLoading && hasMoreAudit && (
                                <div className="super-admin-pagination">
                                    <span>{auditLogs.length} recent entries loaded</span>
                                    <button
                                        onClick={() => {
                                            setIsLoading(true);
                                            setError(null);
                                            void loadAudit(auditOffset, true);
                                        }}
                                    >
                                        Load older entries
                                    </button>
                                </div>
                            )}
                        </section>
                    )}

                    {section === "system" && (
                        <section className="super-admin-panel">
                            <div className="super-admin-panel-heading">
                                <div>
                                    <h2>System status &amp; configuration</h2>
                                    <p>Read-only operational information. Secrets are never shown.</p>
                                </div>
                                <button onClick={refreshCurrentSection} disabled={isLoading}>
                                    Refresh
                                </button>
                            </div>
                            {isLoading ? (
                                <p className="super-admin-empty">Checking system…</p>
                            ) : (
                                <div className="system-info-grid">
                                    <article>
                                        <span>API status</span>
                                        <strong className={health?.status === "ok" ? "healthy" : "unhealthy"}>
                                            {health?.status === "ok" ? "Online" : health?.status ?? "Unavailable"}
                                        </strong>
                                    </article>
                                    <article>
                                        <span>Application</span>
                                        <strong>{configuration?.project_name ?? health?.app ?? "—"}</strong>
                                    </article>
                                    <article>
                                        <span>API version</span>
                                        <strong>{health?.version ?? "—"}</strong>
                                    </article>
                                    <article>
                                        <span>Access token lifetime</span>
                                        <strong>
                                            {configuration
                                                ? `${configuration.access_token_expire_minutes} minutes`
                                                : "—"}
                                        </strong>
                                    </article>
                                    <article>
                                        <span>Alert proximity radius</span>
                                        <strong>
                                            {configuration
                                                ? `${configuration.coastal_alert_radius_km} km`
                                                : "—"}
                                        </strong>
                                    </article>
                                </div>
                            )}
                        </section>
                    )}
                </section>
            </main>
        </div>
    );
}
