import type { ReactNode } from "react";
import type { MapAnalytics, MapAnalyticsTrendDay } from "../services/api";
import "./CoastalMapAnalytics.css";

interface CoastalMapAnalyticsProps {
    data: MapAnalytics | null;
    loading: boolean;
    error: string | null;
    onRetry: () => void;
}

const TREND_SERIES = [
    {
        key: "coastal_flood_reports",
        label: "Coastal flooding reports",
        color: "#38bdf8",
    },
    {
        key: "high_wave_reports",
        label: "High-wave reports",
        color: "#fbbf24",
    },
    {
        key: "cyclone_reports",
        label: "Cyclone reports",
        color: "#fb7185",
    },
    {
        key: "coastal_erosion_reports",
        label: "Coastal erosion reports",
        color: "#a78bfa",
    },
    {
        key: "verified_incidents",
        label: "Verified incidents",
        color: "#34d399",
        dashed: true,
    },
] as const;

const RISK_SEGMENTS = [
    { key: "low", label: "Low risk", color: "#34d399" },
    { key: "medium", label: "Medium risk", color: "#fbbf24" },
    { key: "high", label: "High risk", color: "#fb7185" },
] as const;

function formatRange(start: string, end: string): string {
    const format = (value: string) =>
        new Intl.DateTimeFormat(undefined, {
            timeZone: "UTC",
            month: "short",
            day: "numeric",
        }).format(new Date(value));
    const year = new Intl.DateTimeFormat(undefined, {
        timeZone: "UTC",
        year: "numeric",
    }).format(new Date(end));
    return `${format(start)} – ${format(end)}, ${year} (UTC)`;
}

function formatHazard(value: string): string {
    return value.replaceAll("_", " ").toLocaleLowerCase().replace(
        /\b\w/g,
        (character) => character.toLocaleUpperCase(),
    );
}

function formatStatus(value: string): string {
    return value.replaceAll("_", " ").toLocaleLowerCase().replace(
        /\b\w/g,
        (character) => character.toLocaleUpperCase(),
    );
}

function HazardTrendChart({ trends }: { trends: MapAnalyticsTrendDay[] }) {
    const hasData = trends.some((day) =>
        TREND_SERIES.some((series) => day[series.key] > 0),
    );
    if (!hasData) {
        return <p className="map-analytics-no-data">Insufficient data for this analysis.</p>;
    }

    const width = 520;
    const height = 190;
    const left = 34;
    const right = 10;
    const top = 14;
    const bottom = 34;
    const plotWidth = width - left - right;
    const plotHeight = height - top - bottom;
    const maximum = Math.max(
        1,
        ...trends.flatMap((day) => TREND_SERIES.map((series) => day[series.key])),
    );
    const x = (index: number) =>
        left + (trends.length > 1 ? (index / (trends.length - 1)) * plotWidth : plotWidth / 2);
    const y = (value: number) => top + plotHeight - (value / maximum) * plotHeight;
    const gridValues = [...new Set([0, Math.ceil(maximum / 2), maximum])];

    return (
        <>
            <svg
                className="map-analytics-line-chart"
                viewBox={`0 0 ${width} ${height}`}
                role="img"
                aria-label="Daily reports by hazard and verified incident counts for the last seven days"
            >
                <title>Daily hazard reports and verified incidents</title>
                {gridValues.map((value) => (
                    <g key={value}>
                        <line
                            x1={left}
                            x2={width - right}
                            y1={y(value)}
                            y2={y(value)}
                            className="map-analytics-grid-line"
                        />
                        <text x={left - 7} y={y(value) + 4} textAnchor="end">
                            {value}
                        </text>
                    </g>
                ))}
                {trends.map((day, index) => (
                    <text
                        key={day.date}
                        x={x(index)}
                        y={height - 8}
                        textAnchor="middle"
                    >
                        {new Intl.DateTimeFormat(undefined, {
                            timeZone: "UTC",
                            weekday: "short",
                        }).format(new Date(`${day.date}T00:00:00Z`))}
                    </text>
                ))}
                {TREND_SERIES.map((series) => {
                    const path = trends.map((day, index) =>
                        `${index === 0 ? "M" : "L"} ${x(index)} ${y(day[series.key])}`,
                    ).join(" ");
                    return (
                        <g key={series.key}>
                            <path
                                d={path}
                                fill="none"
                                stroke={series.color}
                                strokeWidth="2.5"
                                strokeDasharray={"dashed" in series ? "5 4" : undefined}
                                strokeLinejoin="round"
                                strokeLinecap="round"
                            />
                            {trends.map((day, index) => (
                                <circle
                                    key={`${series.key}-${day.date}`}
                                    cx={x(index)}
                                    cy={y(day[series.key])}
                                    r="3"
                                    fill={series.color}
                                    aria-label={`${day.date}: ${series.label} — ${day[series.key]}`}
                                >
                                    <title>
                                        {`${day.date}: ${series.label} — ${day[series.key]}`}
                                    </title>
                                </circle>
                            ))}
                        </g>
                    );
                })}
            </svg>
            <ul className="map-analytics-legend" aria-label="Hazard trend legend">
                {TREND_SERIES.map((series) => (
                    <li key={series.key}>
                        <span
                            className={`map-analytics-swatch${"dashed" in series ? " is-dashed" : ""}`}
                            style={{ color: series.color }}
                        />
                        {series.label}
                    </li>
                ))}
            </ul>
        </>
    );
}

function RiskDonut({ data }: { data: MapAnalytics }) {
    const { risk_distribution: distribution } = data;
    const circumference = 2 * Math.PI * 37;

    if (distribution.total === 0) {
        return <p className="map-analytics-no-data">Insufficient data for this analysis.</p>;
    }

    return (
        <div className="map-analytics-risk-content">
            <svg
                className="map-analytics-donut"
                viewBox="0 0 112 112"
                role="img"
                aria-label={`Stored risk assessments: ${distribution.low} low, ${distribution.medium} medium, ${distribution.high} high`}
            >
                <circle
                    cx="56"
                    cy="56"
                    r="37"
                    fill="none"
                    stroke="#25354b"
                    strokeWidth="15"
                />
                {RISK_SEGMENTS.map((segment, index) => {
                    const count = distribution[segment.key];
                    const length = (count / distribution.total) * circumference;
                    const currentOffset = RISK_SEGMENTS
                        .slice(0, index)
                        .reduce(
                            (sum, previous) =>
                                sum +
                                (distribution[previous.key] / distribution.total) *
                                    circumference,
                            0,
                        );
                    if (count === 0) return null;
                    const percentage = (count / distribution.total) * 100;
                    return (
                        <circle
                            key={segment.key}
                            cx="56"
                            cy="56"
                            r="37"
                            fill="none"
                            stroke={segment.color}
                            strokeWidth="15"
                            strokeDasharray={`${length} ${circumference - length}`}
                            strokeDashoffset={-currentOffset}
                            transform="rotate(-90 56 56)"
                            aria-label={`${segment.label}: ${count} (${percentage.toFixed(1)}%)`}
                        >
                            <title>{`${segment.label}: ${count} (${percentage.toFixed(1)}%)`}</title>
                        </circle>
                    );
                })}
                <text x="56" y="53" textAnchor="middle" className="map-analytics-donut-total">
                    {distribution.total}
                </text>
                <text x="56" y="68" textAnchor="middle" className="map-analytics-donut-caption">
                    assessments
                </text>
            </svg>
            <ul className="map-analytics-risk-legend">
                {RISK_SEGMENTS.map((segment) => {
                    const count = distribution[segment.key];
                    const percentage = (count / distribution.total) * 100;
                    return (
                        <li key={segment.key}>
                            <span
                                className="map-analytics-swatch"
                                style={{ color: segment.color }}
                            />
                            <span>{segment.label}</span>
                            <strong>{count} · {percentage.toFixed(1)}%</strong>
                        </li>
                    );
                })}
            </ul>
        </div>
    );
}

function HazardDistribution({ data }: { data: MapAnalytics }) {
    const total = data.hazard_distribution.reduce((sum, item) => sum + item.count, 0);
    if (total === 0) {
        return <p className="map-analytics-no-data">Insufficient data for this analysis.</p>;
    }

    return (
        <ul className="map-analytics-distribution">
            {data.hazard_distribution.map((item) => (
                <li key={item.hazard_type}>
                    <div className="map-analytics-distribution-label">
                        <span>{formatHazard(item.hazard_type)}</span>
                        <strong>{item.count}</strong>
                    </div>
                    <div
                        className="map-analytics-bar-track"
                        role="img"
                        aria-label={`${formatHazard(item.hazard_type)}: ${item.count} reports`}
                    >
                        <span
                            className="map-analytics-bar"
                            style={{ width: `${(item.count / total) * 100}%` }}
                        />
                    </div>
                </li>
            ))}
        </ul>
    );
}

function Statistics({ data }: { data: MapAnalytics }) {
    const statistics = [
        { label: "Total reports", value: data.statistics.total_reports },
        { label: "Verified incidents", value: data.statistics.verified_incidents },
        { label: "Pending reports", value: data.statistics.pending_reports },
        {
            label: "Flagged reports",
            value: data.flagged_reports_available
                ? (data.statistics.flagged_reports ?? 0)
                : "Not tracked",
        },
        { label: "Active alerts", value: data.statistics.active_alerts },
    ];

    return (
        <div className="map-analytics-stat-grid">
            {statistics.map((statistic) => (
                <div className="map-analytics-stat" key={statistic.label}>
                    <span>{statistic.label}</span>
                    <strong>{statistic.value}</strong>
                </div>
            ))}
        </div>
    );
}

function RecentActivity({ data }: { data: MapAnalytics }) {
    if (data.recent_activity.length === 0) {
        return <p className="map-analytics-no-data">Insufficient data for this analysis.</p>;
    }

    return (
        <ul className="map-analytics-activity">
            {data.recent_activity.map((activity) => (
                <li key={activity.id}>
                    <div className="map-analytics-activity-heading">
                        <strong>{formatHazard(activity.hazard_type)}</strong>
                        {activity.severity && (
                            <span className={`map-analytics-severity severity-${activity.severity.toLowerCase()}`}>
                                {formatStatus(activity.severity)}
                            </span>
                        )}
                    </div>
                    <span>{activity.location_name || "Location not recorded"}</span>
                    <time dateTime={activity.occurred_at}>
                        {new Date(activity.occurred_at).toLocaleString()}
                    </time>
                    <span className="map-analytics-activity-status">
                        {activity.source_type === "incident" ? "Incident · " : "Report · "}
                        {formatStatus(activity.verification_status)}
                    </span>
                </li>
            ))}
        </ul>
    );
}

function AnalyticsCard({
    title,
    range,
    children,
}: {
    title: string;
    range: string;
    children: ReactNode;
}) {
    return (
        <section className="map-analytics-card">
            <div className="map-analytics-card-heading">
                <h3>{title}</h3>
                <span>{range}</span>
            </div>
            {children}
        </section>
    );
}

export default function CoastalMapAnalytics({
    data,
    loading,
    error,
    onRetry,
}: CoastalMapAnalyticsProps) {
    if (loading && !data) {
        return (
            <div className="map-analytics-state" role="status">
                <span className="map-analytics-spinner" />
                <strong>Loading area analytics</strong>
                <p>Summarizing stored reports, incidents, predictions, and alerts.</p>
            </div>
        );
    }

    if (error && !data) {
        return (
            <div className="map-analytics-state map-analytics-error" role="alert">
                <strong>Analytics could not be loaded</strong>
                <p>{error}</p>
                <button type="button" onClick={onRetry}>Retry analytics</button>
            </div>
        );
    }

    if (!data) {
        return (
            <div className="map-analytics-state">
                <strong>Move the map to load area analytics</strong>
                <p>Charts summarize records inside the visible map area.</p>
            </div>
        );
    }

    const range = formatRange(data.range_start, data.range_end);

    return (
        <div className="map-analytics">
            <header className="map-analytics-header">
                <div>
                    <p className="map-analytics-eyebrow">COASTAL INTELLIGENCE</p>
                    <h2>Area analytics</h2>
                    <span>Visible map area · {range}</span>
                </div>
                <button
                    type="button"
                    className="map-analytics-refresh"
                    onClick={onRetry}
                    disabled={loading}
                    aria-label="Refresh area analytics"
                >
                    {loading ? "Updating…" : "Refresh"}
                </button>
            </header>
            {error && (
                <p className="map-analytics-inline-error" role="alert">
                    Refresh failed; showing the last successful data. {error}
                </p>
            )}

            <AnalyticsCard title="Hazard trends · last 7 days" range={range}>
                <p className="map-analytics-caption">
                    Reports by category; verified incident records are shown separately.
                </p>
                <HazardTrendChart trends={data.trends} />
            </AnalyticsCard>

            <AnalyticsCard title="Regional risk assessment" range={range}>
                <p className="map-analytics-caption">
                    Stored assessments in this map area; not confirmed incidents.
                </p>
                <RiskDonut data={data} />
                <p className="map-analytics-method">
                    Low = LOW · Medium = MODERATE · High = HIGH + EXTREME risk levels.
                    The repository’s default training CSVs contain generated synthetic
                    samples; model outputs are not calibrated forecasts or official warnings.
                </p>
            </AnalyticsCard>

            <AnalyticsCard title="Hazard distribution" range={range}>
                <p className="map-analytics-caption">Stored citizen reports by hazard category.</p>
                <HazardDistribution data={data} />
            </AnalyticsCard>

            <AnalyticsCard title="Incident statistics" range={range}>
                <p className="map-analytics-caption">
                    Active alerts are current as of {new Date(data.generated_at).toLocaleTimeString()}.
                </p>
                <Statistics data={data} />
            </AnalyticsCard>

            <AnalyticsCard title="Recent activity" range={range}>
                <RecentActivity data={data} />
            </AnalyticsCard>
        </div>
    );
}
