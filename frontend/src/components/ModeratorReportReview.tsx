import { useEffect, useState } from "react";
import {
    API_BASE_URL,
    decideReport,
    getReportReviewQueue,
    getReportVerificationHistory,
    retryReportVerification,
    type ModerationReport,
    type ReportVerificationRun,
} from "../services/api";
import "./ModeratorReportReview.css";

interface ModeratorReportReviewProps {
    onBack: () => void;
    onLogout: () => void;
}

function mediaUrl(url: string): string {
    return url.startsWith("http://") || url.startsWith("https://")
        ? url
        : `${API_BASE_URL}${url.startsWith("/") ? "" : "/"}${url}`;
}

function formatTime(value: string | null): string {
    return value ? new Date(value).toLocaleString() : "Not provided";
}

export default function ModeratorReportReview({
    onBack,
    onLogout,
}: ModeratorReportReviewProps) {
    const [reports, setReports] = useState<ModerationReport[]>([]);
    const [selectedId, setSelectedId] = useState<number | null>(null);
    const [history, setHistory] = useState<ReportVerificationRun[]>([]);
    const [notes, setNotes] = useState("");
    const [isLoading, setIsLoading] = useState(true);
    const [isSaving, setIsSaving] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [notice, setNotice] = useState<string | null>(null);

    const selected = reports.find((report) => report.id === selectedId) ?? null;

    async function loadQueue() {
        setIsLoading(true);
        setError(null);
        try {
            const data = await getReportReviewQueue();
            setReports(data);
            setSelectedId((current) =>
                current && data.some((report) => report.id === current)
                    ? current
                    : data[0]?.id ?? null,
            );
        } catch (loadError) {
            setError(
                loadError instanceof Error
                    ? loadError.message
                    : "Unable to load citizen reports.",
            );
        } finally {
            setIsLoading(false);
        }
    }

    useEffect(() => {
        let isCurrent = true;
        getReportReviewQueue()
            .then((data) => {
                if (isCurrent) {
                    setReports(data);
                    setSelectedId((current) =>
                        current && data.some((report) => report.id === current)
                            ? current
                            : data[0]?.id ?? null,
                    );
                }
            })
            .catch((loadError: unknown) => {
                if (isCurrent) {
                    setError(
                        loadError instanceof Error
                            ? loadError.message
                            : "Unable to load citizen reports.",
                    );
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

    useEffect(() => {
        if (selectedId === null) {
            return;
        }

        let isCurrent = true;
        getReportVerificationHistory(selectedId)
            .then((data) => {
                if (isCurrent) {
                    setHistory(data);
                }
            })
            .catch((loadError: unknown) => {
                if (isCurrent) {
                    setError(
                        loadError instanceof Error
                            ? loadError.message
                            : "Unable to load verification history.",
                    );
                }
            });
        return () => {
            isCurrent = false;
        };
    }, [selectedId]);

    async function saveDecision(
        status: "VERIFIED" | "REJECTED" | "NEEDS_HUMAN_REVIEW",
    ) {
        if (!selected) {
            return;
        }
        setIsSaving(true);
        setError(null);
        setNotice(null);
        try {
            const updated = await decideReport(selected.id, status, notes.trim());
            setReports((current) =>
                current.map((report) => report.id === updated.id ? updated : report),
            );
            setNotice(`Report #${updated.id} marked ${updated.status}.`);
            setNotes("");
            await loadQueue();
        } catch (saveError) {
            setError(
                saveError instanceof Error
                    ? saveError.message
                    : "Unable to save the moderator decision.",
            );
        } finally {
            setIsSaving(false);
        }
    }

    async function retryVerification() {
        if (!selected) {
            return;
        }
        setIsSaving(true);
        setError(null);
        setNotice(null);
        try {
            const updated = await retryReportVerification(selected.id);
            setReports((current) =>
                current.map((report) => report.id === updated.id ? updated : report),
            );
            setNotice(`Verification rerun for report #${updated.id}.`);
            setHistory(await getReportVerificationHistory(updated.id));
        } catch (retryError) {
            setError(
                retryError instanceof Error
                    ? retryError.message
                    : "Unable to retry verification.",
            );
        } finally {
            setIsSaving(false);
        }
    }

    const evidence = selected?.verification_result;
    const aggregation = evidence?.aggregation;

    return (
        <main className="report-review-page">
            <header className="report-review-header">
                <div>
                    <p className="report-review-eyebrow">COASTALEYE · MODERATION</p>
                    <h1>Citizen Report Verification</h1>
                    <p>Review evidence, possible duplicates, and the rule-based recommendation.</p>
                </div>
                <div className="report-review-header-actions">
                    <button onClick={onBack}>Back to hazard events</button>
                    <button onClick={() => void loadQueue()} disabled={isLoading}>Refresh</button>
                    <button onClick={onLogout}>Logout</button>
                </div>
            </header>

            {error && <div className="report-review-message error" role="alert">{error}</div>}
            {notice && <div className="report-review-message success" role="status">{notice}</div>}

            <div className="report-review-layout">
                <aside className="report-review-queue">
                    <div className="report-review-queue-heading">
                        <h2>Review queue</h2>
                        <span>{reports.length}</span>
                    </div>
                    {isLoading ? (
                        <p className="report-review-empty">Loading reports...</p>
                    ) : reports.length === 0 ? (
                        <p className="report-review-empty">No reports currently need review.</p>
                    ) : reports.map((report) => (
                        <button
                            key={report.id}
                            className={`report-review-queue-item ${selectedId === report.id ? "selected" : ""}`}
                            onClick={() => {
                                setSelectedId(report.id);
                                setNotice(null);
                                setError(null);
                            }}
                        >
                            <strong>{report.title}</strong>
                            <span>#{report.id} · {report.hazard_type.replaceAll("_", " ")}</span>
                            <span>{report.status.replaceAll("_", " ")}</span>
                            <small>{formatTime(report.created_at)}</small>
                        </button>
                    ))}
                </aside>

                <section className="report-review-detail">
                    {!selected ? (
                        <div className="report-review-empty detail-empty">
                            Select a report to inspect its evidence.
                        </div>
                    ) : (
                        <>
                            <div className="report-review-report-heading">
                                <div>
                                    <p className="report-review-eyebrow">
                                        REPORT {selected.report_number || `#${selected.id}`}
                                    </p>
                                    <h2>{selected.title}</h2>
                                    <p>
                                        {selected.hazard_type.replaceAll("_", " ")} · {selected.severity}
                                        {" · "}{selected.location_name || `${selected.latitude.toFixed(4)}, ${selected.longitude.toFixed(4)}`}
                                    </p>
                                </div>
                                <span className="report-review-status">
                                    {selected.status.replaceAll("_", " ")}
                                </span>
                            </div>

                            <section className="report-review-card">
                                <h3>Assessment summary</h3>
                                <div className="report-review-score">
                                    <strong>
                                        {aggregation?.assessment_score == null
                                            ? "Unavailable"
                                            : `${aggregation.assessment_score}/100`}
                                    </strong>
                                    <span>{aggregation?.assessment_category?.replaceAll("_", " ") ?? "Insufficient evidence"}</span>
                                </div>
                                <p className="report-review-disclaimer">
                                    {evidence?.score_label ?? "Heuristic assessment only; not a calibrated probability."}
                                </p>
                                <p>Recommendation: <strong>{aggregation?.recommendation ?? "HUMAN_REVIEW"}</strong></p>
                                <p>Processing: {selected.verification_processing_status ?? "No run recorded"}</p>
                            </section>

                            <section className="report-review-card">
                                <h3>Report details</h3>
                                <p>{selected.description}</p>
                                <p>Incident time: {formatTime(selected.incident_datetime)}</p>
                                <p>Submitted: {formatTime(selected.created_at)}</p>
                                <p>Reporter ID: {selected.user_id}</p>
                            </section>

                            <section className="report-review-card">
                                <h3>Image and media evidence</h3>
                                {selected.media.length === 0 ? (
                                    <p>No media was submitted.</p>
                                ) : (
                                    <div className="report-review-media-list">
                                        {selected.media.map((item) => {
                                            const source = mediaUrl(item.media_url);
                                            return (
                                                <div key={item.id} className="report-review-media">
                                                    {item.media_type === "image" ? (
                                                        <img src={source} alt={`Evidence for report ${selected.id}`} />
                                                    ) : (
                                                        <video src={source} controls />
                                                    )}
                                                    <span>{item.original_filename || `Evidence ${item.id}`}</span>
                                                </div>
                                            );
                                        })}
                                    </div>
                                )}
                                {(evidence?.image_analysis ?? []).map((image) => (
                                    <p key={image.media_id ?? image.status}>
                                        Image analysis: <strong>{image.status}</strong>
                                        {image.predicted_class ? ` · ${image.predicted_class}` : ""}
                                        {image.confidence != null ? ` · ${Math.round(image.confidence * 100)}%` : ""}
                                        {image.explanation ? ` — ${image.explanation}` : ""}
                                    </p>
                                ))}
                            </section>

                            <section className="report-review-card">
                                <h3>Text analysis</h3>
                                <p>Status: {evidence?.text_analysis?.status ?? "Unavailable"}</p>
                                <p>{evidence?.text_analysis?.explanation ?? "No text result available."}</p>
                                <p>Terms: {evidence?.text_analysis?.extracted_hazard_terms?.join(", ") || "None detected"}</p>
                                <p>Severity indicators: {(evidence?.text_analysis?.severity_indicators ?? []).map((item) => `${item.level}: ${item.terms.join(", ")}`).join("; ") || "None detected"}</p>
                                {evidence?.text_analysis?.possible_contradiction && (
                                    <p className="report-review-warning">Potentially contradictory wording detected.</p>
                                )}
                            </section>

                            <section className="report-review-card">
                                <h3>Duplicate, geographic, and temporal checks</h3>
                                <p>Geography: {evidence?.geographic_validation?.status ?? "Unavailable"} — {evidence?.geographic_validation?.explanation ?? "No result available."}</p>
                                <p>Temporal: {evidence?.temporal_validation?.status ?? "Unavailable"} — {evidence?.temporal_validation?.explanation ?? "No result available."}</p>
                                {(evidence?.duplicate_analysis?.matches ?? []).length === 0 ? (
                                    <p>No matching report was found in the configured area/time window.</p>
                                ) : (
                                    <ul>
                                        {evidence?.duplicate_analysis?.matches?.map((match) => (
                                            <li key={match.matched_report_id}>
                                                Possible duplicate #{match.matched_report_id}: {Math.round(match.similarity * 100)}% similarity,
                                                {" "}{match.distance_km} km away, methods: {match.match_methods.join(", ")}.
                                            </li>
                                        ))}
                                    </ul>
                                )}
                                <p>Possible duplicates are referred for review, never rejected automatically.</p>
                            </section>

                            <section className="report-review-card">
                                <h3>Evidence reasoning</h3>
                                <ul>
                                    {(aggregation?.supporting_reasons ?? []).map((reason) => <li key={reason}>{reason}</li>)}
                                    {(aggregation?.confidence_reducing_reasons ?? []).map((reason) => <li key={reason}>{reason}</li>)}
                                    {(!aggregation?.supporting_reasons?.length && !aggregation?.confidence_reducing_reasons?.length) && (
                                        <li>There are no additional evidence reasons to display.</li>
                                    )}
                                </ul>
                            </section>

                            <section className="report-review-card">
                                <h3>Verification history</h3>
                                {history.length === 0 ? (
                                    <p>No verification runs recorded.</p>
                                ) : (
                                    <ol className="report-review-history">
                                        {history.map((run) => (
                                            <li key={run.id}>
                                                <strong>Attempt {run.attempt}: {run.status}</strong>
                                                <span>{run.model_name} · {run.model_version}</span>
                                                <small>{formatTime(run.created_at)}</small>
                                                {run.error_message && <small>{run.error_message}</small>}
                                            </li>
                                        ))}
                                    </ol>
                                )}
                            </section>

                            <section className="report-review-card report-review-actions">
                                <h3>Human decision</h3>
                                <label htmlFor="moderator-notes">Review notes</label>
                                <textarea
                                    id="moderator-notes"
                                    value={notes}
                                    onChange={(event) => setNotes(event.target.value)}
                                    maxLength={2000}
                                    placeholder="Explain the evidence and decision."
                                />
                                <div className="report-review-action-buttons">
                                    <button disabled={isSaving} onClick={() => void saveDecision("VERIFIED")}>Verify report</button>
                                    <button disabled={isSaving} onClick={() => void saveDecision("REJECTED")}>Reject report</button>
                                    <button disabled={isSaving} onClick={() => void saveDecision("NEEDS_HUMAN_REVIEW")}>Request further review</button>
                                    <button disabled={isSaving} onClick={() => void retryVerification()}>Retry verification</button>
                                </div>
                                {selected.moderator_notes && (
                                    <p>Previous moderator notes: {selected.moderator_notes}</p>
                                )}
                            </section>
                        </>
                    )}
                </section>
            </div>
        </main>
    );
}
