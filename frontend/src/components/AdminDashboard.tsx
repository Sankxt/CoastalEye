import { useCallback, useEffect, useMemo, useState } from "react";
import {
    getAdminUsers,
    getOperationalAlerts,
    updateAdminUserRole,
    type AdminUser,
    type OperationalAlert,
    type StoredUser,
} from "../services/api";
import "./AdminDashboard.css";

type AdminSection = "accounts" | "alerts";
type OperationalRole = "CITIZEN" | "MODERATOR" | "AUTHORITY";

const PAGE_SIZE = 100;
const OPERATIONAL_ROLES: OperationalRole[] = [
    "CITIZEN",
    "MODERATOR",
    "AUTHORITY",
];

interface AdminDashboardProps {
    user: StoredUser;
    onLogout: () => void;
    onOpenModeratorDashboard: () => void;
    onOpenCoastalMap?: () => void;
}

function getErrorMessage(error: unknown, fallback: string): string {
    return error instanceof Error ? error.message : fallback;
}

function formatDate(value: string): string {
    return new Date(value).toLocaleString();
}

export default function AdminDashboard({
    user,
    onLogout,
    onOpenModeratorDashboard,
    onOpenCoastalMap,
}: AdminDashboardProps) {
    const [section, setSection] = useState<AdminSection>("accounts");
    const [users, setUsers] = useState<AdminUser[]>([]);
    const [alerts, setAlerts] = useState<OperationalAlert[]>([]);
    const [search, setSearch] = useState("");
    const [roleDrafts, setRoleDrafts] = useState<Record<number, string>>({});
    const [userPage, setUserPage] = useState(0);
    const [hasNextPage, setHasNextPage] = useState(false);
    const [isLoading, setIsLoading] = useState(true);
    const [busyUserId, setBusyUserId] = useState<number | null>(null);
    const [error, setError] = useState<string | null>(null);
    const [notice, setNotice] = useState<string | null>(null);

    const loadUsers = useCallback(async (page = userPage) => {
        try {
            const data = await getAdminUsers(page * PAGE_SIZE, PAGE_SIZE);
            setUsers(data);
            setUserPage(page);
            setHasNextPage(data.length === PAGE_SIZE);
        } catch (loadError) {
            setError(getErrorMessage(loadError, "Unable to load accounts."));
        }
    }, [userPage]);

    const loadAlerts = useCallback(async () => {
        try {
            setAlerts(await getOperationalAlerts());
        } catch (loadError) {
            setError(getErrorMessage(loadError, "Unable to load active alerts."));
        }
    }, []);

    useEffect(() => {
        let isCurrent = true;
        Promise.allSettled([
            getAdminUsers(0, PAGE_SIZE),
            getOperationalAlerts(),
        ])
            .then(([usersResult, alertsResult]) => {
                if (isCurrent) {
                    const failures: string[] = [];
                    if (usersResult.status === "fulfilled") {
                        setUsers(usersResult.value);
                        setHasNextPage(usersResult.value.length === PAGE_SIZE);
                    } else {
                        failures.push(getErrorMessage(usersResult.reason, "Unable to load accounts."));
                    }
                    if (alertsResult.status === "fulfilled") {
                        setAlerts(alertsResult.value);
                    } else {
                        failures.push(getErrorMessage(alertsResult.reason, "Unable to load active alerts."));
                    }
                    if (failures.length > 0) {
                        setError(failures.join(" "));
                    }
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

    const roleCounts = useMemo(
        () => ({
            moderators: users.filter((account) => account.role === "MODERATOR").length,
            authorities: users.filter((account) => account.role === "AUTHORITY").length,
        }),
        [users],
    );

    async function saveRole(account: AdminUser) {
        const role = roleDrafts[account.id];
        if (
            !role ||
            account.id === user.user_id ||
            !OPERATIONAL_ROLES.includes(role as OperationalRole)
        ) {
            return;
        }

        setBusyUserId(account.id);
        setError(null);
        setNotice(null);
        try {
            const updated = await updateAdminUserRole(
                account.id,
                role as OperationalRole,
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

    async function refresh() {
        setIsLoading(true);
        setError(null);
        setNotice(null);
        try {
            if (section === "accounts") {
                await loadUsers();
            } else {
                await loadAlerts();
            }
        } finally {
            setIsLoading(false);
        }
    }

    return (
        <div className="admin-operations-shell">
            <aside className="admin-operations-sidebar">
                <div className="admin-operations-brand">
                    <span className="admin-operations-brand-icon">C</span>
                    <span>
                        <strong>CoastalEye</strong>
                        <small>Operations</small>
                    </span>
                </div>

                <nav aria-label="Admin operations">
                    <button
                        className={section === "accounts" ? "selected" : ""}
                        onClick={() => setSection("accounts")}
                    >
                        <span aria-hidden="true">◉</span>
                        Accounts &amp; roles
                    </button>
                    <button
                        className={section === "alerts" ? "selected" : ""}
                        onClick={() => setSection("alerts")}
                    >
                        <span aria-hidden="true">!</span>
                        Active alerts
                        <b>{alerts.length}</b>
                    </button>
                    <button
                        className="admin-review-link"
                        onClick={onOpenModeratorDashboard}
                    >
                        <span aria-hidden="true">↗</span>
                        Hazard review
                    </button>
                    {onOpenCoastalMap && (
                        <button
                            className="admin-review-link"
                            onClick={onOpenCoastalMap}
                        >
                            <span aria-hidden="true">◎</span>
                            Coastal intelligence map
                        </button>
                    )}
                </nav>

                <div className="admin-operations-sidebar-footer">
                    <span className="admin-role-avatar">A</span>
                    <span>
                        <strong>{user.role}</strong>
                        <small>{user.email}</small>
                    </span>
                </div>
            </aside>

            <main className="admin-operations-main">
                <header className="admin-operations-header">
                    <div>
                        <p className="admin-operations-eyebrow">FIELD OPERATIONS</p>
                        <h1>Admin Operations</h1>
                        <p>Manage operational access and monitor active coastal alerts.</p>
                    </div>
                    <button
                        className="admin-refresh-button"
                        onClick={() => void refresh()}
                        disabled={isLoading}
                    >
                        Refresh
                    </button>
                    <button className="admin-logout-button" onClick={onLogout}>
                        Logout
                    </button>
                </header>

                <section className="admin-operations-content">
                    <div className="admin-metric-grid">
                        <article className="admin-metric-card">
                            <span>Accounts on this page</span>
                            <strong>{users.length}</strong>
                            <small>Account directory</small>
                        </article>
                        <article className="admin-metric-card">
                            <span>Moderators on this page</span>
                            <strong>{roleCounts.moderators}</strong>
                            <small>Hazard review team</small>
                        </article>
                        <article className="admin-metric-card">
                            <span>Authorities on this page</span>
                            <strong>{roleCounts.authorities}</strong>
                            <small>Operational responders</small>
                        </article>
                        <article className="admin-metric-card alert-metric">
                            <span>Active alerts</span>
                            <strong>{alerts.length}</strong>
                            <small>Current emergency notices</small>
                        </article>
                    </div>

                    {error && <div className="admin-message error">{error}</div>}
                    {notice && <div className="admin-message success">{notice}</div>}

                    <div className="admin-section-heading">
                        <div>
                            <p className="admin-operations-eyebrow">
                                {section === "accounts" ? "TEAM DIRECTORY" : "SITUATIONAL AWARENESS"}
                            </p>
                            <h2>{section === "accounts" ? "Accounts & roles" : "Active emergency alerts"}</h2>
                        </div>
                        {section === "accounts" && (
                            <input
                                aria-label="Search accounts"
                                className="admin-account-search"
                                placeholder="Search name, email, role, or ID"
                                value={search}
                                onChange={(event) => setSearch(event.target.value)}
                            />
                        )}
                    </div>

                    {isLoading ? (
                        <div className="admin-empty-state">Loading operations data...</div>
                    ) : section === "accounts" ? (
                        <>
                            <div className="admin-table-wrap">
                                <table className="admin-account-table">
                                    <thead>
                                        <tr>
                                            <th>Account</th>
                                            <th>Current role</th>
                                            <th>Status</th>
                                            <th>Assign operational role</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {filteredUsers.map((account) => {
                                            const canManage =
                                                account.id !== user.user_id &&
                                                !["ADMIN", "SUPER_ADMIN"].includes(account.role);
                                            const draft = roleDrafts[account.id] ?? account.role;
                                            return (
                                                <tr key={account.id}>
                                                    <td>
                                                        <strong>{account.full_name || "Unnamed account"}</strong>
                                                        <small>{account.email} · ID {account.id}</small>
                                                    </td>
                                                    <td><span className={`admin-role-pill role-${account.role.toLowerCase()}`}>{account.role}</span></td>
                                                    <td>
                                                        <span className={account.is_active ? "admin-status active" : "admin-status inactive"}>
                                                            {account.is_active ? "Active" : "Disabled"}
                                                        </span>
                                                    </td>
                                                    <td>
                                                        <div className="admin-role-control">
                                                            <select
                                                                aria-label={`Role for ${account.email}`}
                                                                value={draft}
                                                                disabled={!canManage || busyUserId === account.id}
                                                                onChange={(event) =>
                                                                    setRoleDrafts((current) => ({
                                                                        ...current,
                                                                        [account.id]: event.target.value,
                                                                    }))
                                                                }
                                                            >
                                                                {!OPERATIONAL_ROLES.includes(account.role as OperationalRole) && (
                                                                    <option value={account.role} disabled>{account.role}</option>
                                                                )}
                                                                {OPERATIONAL_ROLES.map((role) => (
                                                                    <option key={role} value={role}>{role}</option>
                                                                ))}
                                                            </select>
                                                            <button
                                                                disabled={
                                                                    !canManage ||
                                                                    !roleDrafts[account.id] ||
                                                                    roleDrafts[account.id] === account.role ||
                                                                    busyUserId === account.id
                                                                }
                                                                onClick={() => void saveRole(account)}
                                                            >
                                                                {busyUserId === account.id ? "Saving..." : "Save"}
                                                            </button>
                                                        </div>
                                                    </td>
                                                </tr>
                                            );
                                        })}
                                    </tbody>
                                </table>
                                {filteredUsers.length === 0 && (
                                    <div className="admin-empty-state">No matching accounts found.</div>
                                )}
                            </div>
                            {!search && (
                                <div className="admin-pagination">
                                    <button
                                        disabled={userPage === 0 || isLoading}
                                        onClick={() => {
                                            setIsLoading(true);
                                            void loadUsers(userPage - 1).finally(() => setIsLoading(false));
                                        }}
                                    >
                                        Previous
                                    </button>
                                    <span>Page {userPage + 1}</span>
                                    <button
                                        disabled={!hasNextPage || isLoading}
                                        onClick={() => {
                                            setIsLoading(true);
                                            void loadUsers(userPage + 1).finally(() => setIsLoading(false));
                                        }}
                                    >
                                        Next
                                    </button>
                                </div>
                            )}
                        </>
                    ) : (
                        <div className="admin-alert-list">
                            {alerts.map((alert) => (
                                <article className="admin-alert-card" key={alert.id}>
                                    <div className={`admin-alert-severity severity-${alert.severity.toLowerCase()}`}>
                                        {alert.severity}
                                    </div>
                                    <div className="admin-alert-copy">
                                        <h3>{alert.title}</h3>
                                        <p>{alert.description}</p>
                                        <div className="admin-alert-meta">
                                            <span>{alert.hazard_type.replaceAll("_", " ")}</span>
                                            <span>{alert.target_region_name || "Regional alert"}</span>
                                            <span>{alert.radius_km} km radius</span>
                                            <span>Issued {formatDate(alert.created_at)}</span>
                                        </div>
                                    </div>
                                </article>
                            ))}
                            {alerts.length === 0 && (
                                <div className="admin-empty-state">There are no active alerts right now.</div>
                            )}
                        </div>
                    )}
                </section>
            </main>
        </div>
    );
}
