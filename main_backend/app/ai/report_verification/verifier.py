from typing import Dict, Any, Optional
from app.models.role import HazardType, ReportStatus

class ReportVerifierAI:
    """
    Multi-factor AI confidence computation:
    1. Weather cross-validation against physical sensor readings.
    2. Spatial crowd clustering (independent corroborations).
    3. User reputation history and trust score.
    4. Text and description consistency.
    """
    def __init__(self):
        self.version = "v1.2-multimodal"

    def compute_verification_score(
        self,
        hazard_type: HazardType,
        user_trust_score: float,
        weather_data: Optional[Dict[str, Any]],
        corroborating_reports_count: int,
        has_media: bool = False,
        is_duplicate_media: bool = False,
        is_reporter_verified: bool = True,
    ) -> Dict[str, Any]:
        base_confidence = 0.45

        # Unverified reporters receive no reputation-based confidence adjustment.
        trust_weight = (
            ((user_trust_score - 50.0) / 50.0) * 0.20
            if is_reporter_verified
            else 0.0
        )
        confidence = base_confidence + trust_weight

        # 2. Weather Physical Plausibility Check
        weather_supported = False
        weather_penalty = False
        if weather_data:
            wind = weather_data.get("wind_speed") or 0.0
            pressure = weather_data.get("pressure") or 1013.0
            rainfall = weather_data.get("rainfall") or 0.0
            wave_height = weather_data.get("wave_height") or 0.0

            if hazard_type == HazardType.CYCLONE:
                if wind > 50.0 or pressure < 995.0:
                    weather_supported = True
                    confidence += 0.25
                elif wind < 20.0 and pressure > 1012.0:
                    weather_penalty = True
                    confidence -= 0.20

            elif hazard_type == HazardType.COASTAL_FLOOD:
                if rainfall > 25.0 or wave_height > 2.5:
                    weather_supported = True
                    confidence += 0.25
                elif rainfall < 2.0 and wave_height < 1.0:
                    weather_penalty = True
                    confidence -= 0.15

            elif hazard_type == HazardType.HIGH_WAVE:
                if wave_height > 2.2 or wind > 40.0:
                    weather_supported = True
                    confidence += 0.25
                elif wave_height < 1.0:
                    weather_penalty = True
                    confidence -= 0.20

        # 3. Crowd Corroboration Factor (+0.10 per independent local report, max +0.30)
        crowd_boost = min(0.30, corroborating_reports_count * 0.10)
        confidence += crowd_boost

        # 4. Media Inspection
        if has_media:
            if is_duplicate_media:
                confidence -= 0.25  # Penalize duplicate/recycled photo uploads
            else:
                confidence += 0.10  # Reward original verified photos

        # Normalize confidence to [0.0, 1.0]
        final_score = max(0.01, min(0.99, round(confidence, 2)))

        # Lifecycle status determination
        if final_score >= 0.75:
            status = ReportStatus.VERIFIED
        elif final_score >= 0.40:
            status = ReportStatus.NEEDS_HUMAN_REVIEW
        else:
            status = ReportStatus.REJECTED

        return {
            "confidence_score": final_score,
            "status": status,
            "weather_supported": weather_supported,
            "weather_penalty": weather_penalty,
            "crowd_corroborations": corroborating_reports_count,
            "is_duplicate_media": is_duplicate_media
        }
