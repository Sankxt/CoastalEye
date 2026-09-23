import { useRef, useState } from "react";
import type { ChangeEvent, FormEvent } from "react";
import { getAccessToken } from "../services/api";
import "./ReportHazard.css";

interface ReportHazardProps {
    onClose: () => void;
    onSubmitted?: () => void;
}

const API_BASE_URL = "http://localhost:8000";

const HAZARD_TYPES = [
    { value: "COASTAL_FLOOD", label: "Coastal Flood" },
    { value: "CYCLONE", label: "Cyclone" },
    { value: "STORM_SURGE", label: "Storm Surge" },
    { value: "HIGH_TIDE", label: "High Tide" },
    { value: "ROUGH_SEA", label: "Rough Sea" },
    { value: "OIL_SPILL", label: "Oil Spill" },
    { value: "FLOATING_DEBRIS", label: "Floating Debris" },
    { value: "STRONG_WINDS", label: "Strong Winds" },
];

const SEVERITIES = [
    { value: "LOW", label: "Low" },
    { value: "MEDIUM", label: "Medium" },
    { value: "HIGH", label: "High" },
    { value: "CRITICAL", label: "Critical" },
];

function getErrorMessage(data: unknown): string {
    if (typeof data === "string") {
        return data;
    }

    if (data && typeof data === "object") {
        const errorData = data as {
            detail?: unknown;
            message?: unknown;
            error?: unknown;
        };

        if (typeof errorData.detail === "string") {
            return errorData.detail;
        }

        if (typeof errorData.message === "string") {
            return errorData.message;
        }

        if (typeof errorData.error === "string") {
            return errorData.error;
        }

        if (Array.isArray(errorData.detail)) {
            return errorData.detail
                .map((item: unknown) => {
                    if (typeof item === "string") {
                        return item;
                    }

                    if (item && typeof item === "object") {
                        const itemData = item as {
                            msg?: unknown;
                            message?: unknown;
                        };

                        if (typeof itemData.msg === "string") {
                            return itemData.msg;
                        }

                        if (typeof itemData.message === "string") {
                            return itemData.message;
                        }

                        return JSON.stringify(item);
                    }

                    return String(item);
                })
                .join(", ");
        }

        try {
            return JSON.stringify(data);
        } catch {
            return "Something went wrong.";
        }
    }

    return "Something went wrong while submitting the report.";
}

export default function ReportHazard({
    onClose,
    onSubmitted,
}: ReportHazardProps) {
    const [hazardType, setHazardType] = useState("COASTAL_FLOOD");
    const [severity, setSeverity] = useState("MEDIUM");
    const [description, setDescription] = useState("");
    const [latitude, setLatitude] = useState<number | null>(null);
    const [longitude, setLongitude] = useState<number | null>(null);
    const [locationName, setLocationName] = useState("");

    const [selectedFile, setSelectedFile] = useState<File | null>(null);
    const [filePreview, setFilePreview] = useState<string | null>(null);

    const [locationLoading, setLocationLoading] = useState(false);
    const [submitting, setSubmitting] = useState(false);

    const [success, setSuccess] = useState("");
    const [error, setError] = useState("");

    const fileInputRef = useRef<HTMLInputElement | null>(null);

    // ---------------------------------------------------------
    // Detect GPS Location
    // ---------------------------------------------------------
    const detectLocation = () => {
        setError("");

        if (!navigator.geolocation) {
            setError("Geolocation is not supported by your browser.");
            return;
        }

        setLocationLoading(true);

        navigator.geolocation.getCurrentPosition(
            (position) => {
                const lat = position.coords.latitude;
                const lng = position.coords.longitude;

                setLatitude(lat);
                setLongitude(lng);

                setLocationLoading(false);
            },
            (locationError) => {
                console.error("Location error:", locationError);

                let message = "Unable to detect your location.";

                if (locationError.code === 1) {
                    message =
                        "Location permission was denied. Please allow location access in your browser.";
                } else if (locationError.code === 2) {
                    message = "Your location could not be determined.";
                } else if (locationError.code === 3) {
                    message = "Location request timed out. Please try again.";
                }

                setError(message);
                setLocationLoading(false);
            },
            {
                enableHighAccuracy: true,
                timeout: 10000,
                maximumAge: 0,
            }
        );
    };

    // ---------------------------------------------------------
    // File Selection
    // ---------------------------------------------------------
    const handleFileChange = (event: ChangeEvent<HTMLInputElement>) => {
        setError("");

        const file = event.target.files?.[0];

        if (!file) {
            return;
        }

        const isImage = file.type.startsWith("image/");
        const isVideo = file.type.startsWith("video/");

        if (!isImage && !isVideo) {
            setError("Please select a valid image or video file.");

            event.target.value = "";
            setSelectedFile(null);
            setFilePreview(null);

            return;
        }

        // 20 MB maximum
        const maxSize = 20 * 1024 * 1024;

        if (file.size > maxSize) {
            setError("File size must be less than 20 MB.");

            event.target.value = "";
            setSelectedFile(null);
            setFilePreview(null);

            return;
        }

        setSelectedFile(file);

        const previewUrl = URL.createObjectURL(file);
        setFilePreview(previewUrl);
    };

    // ---------------------------------------------------------
    // Remove Selected File
    // ---------------------------------------------------------
    const removeFile = () => {
        if (filePreview) {
            URL.revokeObjectURL(filePreview);
        }

        setSelectedFile(null);
        setFilePreview(null);

        if (fileInputRef.current) {
            fileInputRef.current.value = "";
        }
    };

    // ---------------------------------------------------------
    // Open File Picker
    // ---------------------------------------------------------
    const openFilePicker = () => {
        fileInputRef.current?.click();
    };

    // ---------------------------------------------------------
    // Submit Report
    // ---------------------------------------------------------
    const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();

        setError("");
        setSuccess("");

        // Validation
        if (!description.trim()) {
            setError("Please describe the hazard.");
            return;
        }

        if (latitude === null || longitude === null) {
            setError("Please detect your GPS location before submitting.");
            return;
        }

        const token = getAccessToken();

        if (!token) {
            setError("Your session has expired. Please log in again.");
            return;
        }

        setSubmitting(true);

        try {
            // =====================================================
            // STEP 1: CREATE HAZARD REPORT
            // =====================================================

            const reportResponse = await fetch(
                `${API_BASE_URL}/api/v1/reports`,
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        Authorization: `Bearer ${token}`,
                    },
                    body: JSON.stringify({
                        hazard_type: hazardType,
                        severity,
                        description: description.trim(),
                        latitude,
                        longitude,
                        location_name: locationName.trim() || null,
                    }),
                }
            );

            const reportData = await reportResponse.json();

            if (!reportResponse.ok) {
                throw new Error(getErrorMessage(reportData));
            }

            // Backend ReportRead contains:
            // id, user_id, hazard_type, severity, etc.
            const reportId = reportData.id;

            if (!reportId) {
                throw new Error(
                    "Report was created, but the server did not return a report ID."
                );
            }

            // =====================================================
            // STEP 2: UPLOAD PHOTO / VIDEO
            // =====================================================

            if (selectedFile) {
                const formData = new FormData();

                // IMPORTANT:
                // Backend expects the multipart field name to be "file"
                formData.append("file", selectedFile);

                const mediaResponse = await fetch(
                    `${API_BASE_URL}/api/v1/reports/${reportId}/media`,
                    {
                        method: "POST",
                        headers: {
                            Authorization: `Bearer ${token}`,
                        },
                        body: formData,
                    }
                );

                const mediaData = await mediaResponse.json();

                if (!mediaResponse.ok) {
                    throw new Error(
                        `Report created, but media upload failed: ${getErrorMessage(
                            mediaData
                        )}`
                    );
                }
            }

            // =====================================================
            // SUCCESS
            // =====================================================

            setSuccess(
                selectedFile
                    ? "Hazard report and media submitted successfully. AI verification has started."
                    : "Hazard report submitted successfully. AI verification has started."
            );

            // Clear form
            setDescription("");
            setLocationName("");
            setLatitude(null);
            setLongitude(null);
            setHazardType("COASTAL_FLOOD");
            setSeverity("MEDIUM");

            removeFile();

            // Give user time to see success message,
            // then close the modal and refresh dashboard.
            setTimeout(() => {
                if (onSubmitted) {
                    onSubmitted();
                }

                onClose();
            }, 1500);
        } catch (err: unknown) {
            console.error("Report submission error:", err);

            if (err instanceof Error) {
                setError(err.message);
            } else {
                setError("Unable to submit hazard report.");
            }
        } finally {
            setSubmitting(false);
        }
    };

    // ---------------------------------------------------------
    // Format File Size
    // ---------------------------------------------------------
    const formatFileSize = (bytes: number) => {
        if (bytes < 1024) {
            return `${bytes} B`;
        }

        if (bytes < 1024 * 1024) {
            return `${(bytes / 1024).toFixed(1)} KB`;
        }

        return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
    };

    return (
        <div
            className="report-modal-overlay"
            onClick={(event) => {
                if (event.target === event.currentTarget && !submitting) {
                    onClose();
                }
            }}
        >
            <div
                className="report-modal"
                role="dialog"
                aria-modal="true"
                aria-labelledby="report-hazard-title"
            >
                {/* =================================================
                    HEADER
                ================================================== */}
                <div className="report-modal-header">
                    <div>
                        <h2 id="report-hazard-title">
                            🚨 Report a Hazard
                        </h2>

                        <p>
                            Help keep your coastal community safe by
                            reporting hazards.
                        </p>
                    </div>

                    <button
                        type="button"
                        className="report-modal-close"
                        onClick={onClose}
                        disabled={submitting}
                        aria-label="Close"
                    >
                        ×
                    </button>
                </div>

                {/* =================================================
                    FORM
                ================================================== */}
                <form
                    className="report-form"
                    onSubmit={handleSubmit}
                >
                    {/* =============================================
                        HAZARD TYPE + SEVERITY
                    ============================================== */}
                    <div className="report-form-row">
                        <div className="report-form-group">
                            <label htmlFor="hazard-type">
                                Hazard Type
                            </label>

                            <select
                                id="hazard-type"
                                value={hazardType}
                                onChange={(event) =>
                                    setHazardType(event.target.value)
                                }
                                disabled={submitting}
                                required
                            >
                                {HAZARD_TYPES.map((hazard) => (
                                    <option
                                        key={hazard.value}
                                        value={hazard.value}
                                    >
                                        {hazard.label}
                                    </option>
                                ))}
                            </select>
                        </div>

                        <div className="report-form-group">
                            <label htmlFor="hazard-severity">
                                Severity
                            </label>

                            <select
                                id="hazard-severity"
                                value={severity}
                                onChange={(event) =>
                                    setSeverity(event.target.value)
                                }
                                disabled={submitting}
                                required
                            >
                                {SEVERITIES.map((level) => (
                                    <option
                                        key={level.value}
                                        value={level.value}
                                    >
                                        {level.label}
                                    </option>
                                ))}
                            </select>
                        </div>
                    </div>

                    {/* =============================================
                        DESCRIPTION
                    ============================================== */}
                    <div className="report-form-group">
                        <label htmlFor="hazard-description">
                            Description
                        </label>

                        <textarea
                            id="hazard-description"
                            value={description}
                            onChange={(event) =>
                                setDescription(event.target.value)
                            }
                            placeholder="Describe what you observed..."
                            rows={5}
                            disabled={submitting}
                            required
                        />

                        <small>
                            Provide as much useful information as possible.
                        </small>
                    </div>

                    {/* =============================================
                        LOCATION
                    ============================================== */}
                    <div className="report-form-group">
                        <label>Location</label>

                        <div className="report-location-box">
                            <div className="report-location-info">
                                <span className="report-location-icon">
                                    📍
                                </span>

                                <div>
                                    {latitude !== null &&
                                        longitude !== null ? (
                                        <>
                                            <strong>
                                                GPS location detected
                                            </strong>

                                            <span>
                                                Latitude:{" "}
                                                {latitude.toFixed(6)}
                                                {" • "}
                                                Longitude:{" "}
                                                {longitude.toFixed(6)}
                                            </span>
                                        </>
                                    ) : (
                                        <>
                                            <strong>
                                                Location not detected
                                            </strong>

                                            <span>
                                                Detect your current GPS
                                                location to submit the
                                                report.
                                            </span>
                                        </>
                                    )}
                                </div>
                            </div>

                            <button
                                type="button"
                                className="report-location-button"
                                onClick={detectLocation}
                                disabled={
                                    locationLoading || submitting
                                }
                            >
                                {locationLoading
                                    ? "Detecting..."
                                    : latitude !== null
                                        ? "Update Location"
                                        : "Detect Location"}
                            </button>
                        </div>
                    </div>

                    {/* =============================================
                        LOCATION NAME
                    ============================================== */}
                    <div className="report-form-group">
                        <label htmlFor="location-name">
                            Location Name
                            <span className="optional-label">
                                {" "}
                                (Optional)
                            </span>
                        </label>

                        <input
                            id="location-name"
                            type="text"
                            value={locationName}
                            onChange={(event) =>
                                setLocationName(event.target.value)
                            }
                            placeholder="Example: Juhu Beach, Mumbai"
                            disabled={submitting}
                        />
                    </div>

                    {/* =============================================
                        PHOTO / VIDEO UPLOAD
                    ============================================== */}
                    <div className="report-form-group">
                        <label>
                            Photo / Video
                            <span className="optional-label">
                                {" "}
                                (Optional)
                            </span>
                        </label>

                        <input
                            ref={fileInputRef}
                            type="file"
                            accept="image/*,video/*"
                            onChange={handleFileChange}
                            disabled={submitting}
                            style={{ display: "none" }}
                        />

                        {!selectedFile ? (
                            <button
                                type="button"
                                className="report-media-box"
                                onClick={openFilePicker}
                                disabled={submitting}
                            >
                                <span className="report-media-icon">
                                    📷
                                </span>

                                <span className="report-media-title">
                                    Add Photo / Video
                                </span>

                                <span className="report-media-subtitle">
                                    Upload visual evidence of the hazard
                                    <br />
                                    Maximum file size: 20 MB
                                </span>
                            </button>
                        ) : (
                            <div className="report-selected-media">
                                {/* Image Preview */}
                                {selectedFile.type.startsWith("image/") &&
                                    filePreview && (
                                        <img
                                            src={filePreview}
                                            alt="Selected hazard evidence"
                                            className="report-media-preview"
                                        />
                                    )}

                                {/* Video Preview */}
                                {selectedFile.type.startsWith("video/") &&
                                    filePreview && (
                                        <video
                                            src={filePreview}
                                            className="report-media-preview"
                                            controls
                                        />
                                    )}

                                <div className="report-selected-media-info">
                                    <div>
                                        <strong>
                                            {selectedFile.name}
                                        </strong>

                                        <span>
                                            {formatFileSize(
                                                selectedFile.size
                                            )}
                                            {" • "}
                                            {selectedFile.type.startsWith(
                                                "image/"
                                            )
                                                ? "Image"
                                                : "Video"}
                                        </span>
                                    </div>

                                    <button
                                        type="button"
                                        className="report-remove-media"
                                        onClick={removeFile}
                                        disabled={submitting}
                                    >
                                        Remove
                                    </button>
                                </div>
                            </div>
                        )}
                    </div>

                    {/* =============================================
                        SUCCESS MESSAGE
                    ============================================== */}
                    {success && (
                        <div
                            className="report-success-message"
                            role="status"
                        >
                            <span>✓</span>
                            <span>{success}</span>
                        </div>
                    )}

                    {/* =============================================
                        ERROR MESSAGE
                    ============================================== */}
                    {error && (
                        <div
                            className="report-error-message"
                            role="alert"
                        >
                            <span>⚠</span>
                            <span>{error}</span>
                        </div>
                    )}

                    {/* =============================================
                        ACTIONS
                    ============================================== */}
                    <div className="report-form-actions">
                        <button
                            type="button"
                            className="report-cancel-button"
                            onClick={onClose}
                            disabled={submitting}
                        >
                            Cancel
                        </button>

                        <button
                            type="submit"
                            className="report-submit-button"
                            disabled={submitting}
                        >
                            {submitting ? (
                                <>
                                    <span className="report-spinner" />
                                    {selectedFile
                                        ? "Submitting & Uploading..."
                                        : "Submitting..."}
                                </>
                            ) : (
                                "Submit Report"
                            )}
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
}