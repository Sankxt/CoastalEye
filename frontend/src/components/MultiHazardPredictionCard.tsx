import { useState } from "react";
import {
    getMultiHazardPrediction,
    type HazardPrediction,
    type MultiHazardPrediction,
} from "../services/api";
import "./MultiHazardPredictionCard.css";

interface MultiHazardPredictionCardProps {
    latitude: number;
    longitude: number;
}

function formatTime(value: string | null): string {
    return value ? new Date(value).toLocaleString() : "Unavailable";
}

function PredictionItem({
    title,
    prediction,
}: {
    title: string;
    prediction: HazardPrediction;
}) {
    return (
        <article className="risk-prediction-item">
            <div className="risk-prediction-item-heading">
                <h4>{title}</h4>
                <span className={`risk-level risk-level-${prediction.risk_level.toLowerCase()}`}>
                    {prediction.risk_level}
                </span>
            </div>
            <p className="risk-prediction-score">
                Model estimate: <strong>{Math.round(prediction.probability * 100)}%</strong>
            </p>
            <p className="risk-prediction-model">
                {prediction.model_name} · {prediction.model_version}
            </p>
        </article>
    );
}

export default function MultiHazardPredictionCard({
    latitude,
    longitude,
}: MultiHazardPredictionCardProps) {
    const [prediction, setPrediction] = useState<MultiHazardPrediction | null>(null);
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);

    async function runAssessment() {
        setIsLoading(true);
        setError(null);
        try {
            setPrediction(
                await getMultiHazardPrediction(
                    latitude,
                    longitude,
                    undefined,
                    true,
                ),
            );
        } catch (requestError) {
            setError(
                requestError instanceof Error
                    ? requestError.message
                    : "Unable to load the coastal risk estimate.",
            );
            setPrediction(null);
        } finally {
            setIsLoading(false);
        }
    }

    return (
        <section className="multi-hazard-card" aria-labelledby="multi-hazard-title">
            <div className="multi-hazard-heading">
                <div>
                    <p className="multi-hazard-eyebrow">PHASE 4 · RISK OUTLOOK</p>
                    <h3 id="multi-hazard-title">Coastal Hazard Estimates</h3>
                    <p>
                        Current-condition estimates for cyclone, coastal flood, and high waves
                        near your saved monitoring point.
                    </p>
                </div>
                <button
                    type="button"
                    className="multi-hazard-refresh"
                    onClick={() => void runAssessment()}
                    disabled={isLoading}
                >
                    {isLoading ? "Checking..." : "Refresh and assess"}
                </button>
            </div>

            <p className="multi-hazard-privacy">
                Refresh checks the nearest fixed coastal checkpoint, not your exact GPS
                coordinates. Weather data is provided by Open-Meteo when available.
            </p>

            {error && <p className="multi-hazard-error" role="alert">{error}</p>}

            {prediction ? (
                <>
                    <div className="multi-hazard-summary">
                        <div>
                            <span>Composite risk score</span>
                            <strong>{prediction.composite_risk_score}/100</strong>
                        </div>
                        <span className={`risk-level risk-level-${prediction.overall_risk_level.toLowerCase()}`}>
                            {prediction.overall_risk_level} OVERALL
                        </span>
                    </div>

                    <div className="risk-prediction-grid">
                        <PredictionItem title="Cyclone" prediction={prediction.cyclone_prediction} />
                        <PredictionItem title="Coastal flood" prediction={prediction.flood_prediction} />
                        <PredictionItem title="High waves" prediction={prediction.wave_prediction} />
                    </div>
                    <p className="multi-hazard-disclaimer">
                        Experimental model estimates are not calibrated forecasts or official warnings.
                        The repository’s default training datasets contain generated synthetic samples.
                    </p>

                    <div className="multi-hazard-data">
                        <h4>Data used</h4>
                        <p>
                            Source: <strong>{prediction.data_quality.data_source.replaceAll("_", " ")}</strong>
                            {" · "}Live refresh: {prediction.data_quality.live_refresh_status.replaceAll("_", " ")}
                        </p>
                        {prediction.data_quality.checkpoint_name && (
                            <p>
                                Checkpoint: {prediction.data_quality.checkpoint_name}
                                {prediction.data_quality.checkpoint_distance_km != null
                                    ? ` · ${prediction.data_quality.checkpoint_distance_km} km away`
                                    : ""}
                            </p>
                        )}
                        <p>
                            Weather observation: {formatTime(prediction.data_quality.weather_observation_timestamp)}
                            {prediction.data_quality.weather_observation_age_minutes != null
                                ? ` (${prediction.data_quality.weather_observation_age_minutes} min old)`
                                : ""}
                            {" · "}Marine observation: {formatTime(prediction.data_quality.ocean_observation_timestamp)}
                            {prediction.data_quality.ocean_observation_age_minutes != null
                                ? ` (${prediction.data_quality.ocean_observation_age_minutes} min old)`
                                : ""}
                        </p>
                        {prediction.data_quality.used_fallback_inputs.length > 0 && (
                            <p>
                                Assumed inputs: {prediction.data_quality.used_fallback_inputs.join(", ").replaceAll("_", " ")}
                            </p>
                        )}
                    </div>

                    <details className="multi-hazard-limitations">
                        <summary>Model data notes</summary>
                        <p>
                            Outputs are saved model estimates, not confirmed incidents.
                            The default CSVs are generated training samples and artifact
                            provenance is not recorded. Missing local measurements may
                            be filled by the assumptions listed above; no separate
                            storm-surge model is configured.
                        </p>
                    </details>
                </>
            ) : (
                <div className="multi-hazard-empty">
                    <strong>{isLoading ? "Preparing risk estimates..." : "No estimate loaded yet"}</strong>
                    <span>
                        {isLoading
                            ? "Checking the nearest supported coastal checkpoint and stored telemetry."
                            : "Select “Refresh and assess” to calculate a current-condition estimate."}
                    </span>
                </div>
            )}
        </section>
    );
}
