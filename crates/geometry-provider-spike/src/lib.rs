//! Isolated, non-production provider spike. No provider-native types escape this crate.

use i_curve::{CurveBuilder, FillRule as CurveFillRule, FloatCurveOverlay, OverlayRule as CurveOverlayRule};
use i_overlay::core::fill_rule::FillRule;
use i_overlay::core::overlay_rule::OverlayRule;
use i_overlay::float::scale::FixedScaleFloatOverlay;
use i_overlay::float::relate::FloatRelate;

/// Intersects two polygonal shapes using a pinned iOverlay precision scale.
pub fn polygon_intersection(
    subject: &Vec<Vec<[f64; 2]>>,
    clip: &Vec<Vec<[f64; 2]>>,
    scale: f64,
) -> Result<bool, String> {
    if !scale.is_finite() || scale <= 0.0 {
        return Err("scale must be finite and positive".into());
    }
    let result = subject
        .overlay_with_fixed_scale(clip, OverlayRule::Intersect, FillRule::EvenOdd, scale)
        .map_err(|error| format!("fixed-scale overlay rejected: {error:?}"))?;
    Ok(!result.is_empty())
}

/// Builds a small closed curve shape for the analytic-curve provider smoke tests.
pub fn cubic_lobed_shape() -> Result<i_curve::FloatCurveShape<[f64; 2]>, String> {
    let mut builder = CurveBuilder::new();
    builder.move_to([0.0_f64, 0.0]).map_err(|e| format!("{e:?}"))?;
    builder.cubic_to([0.0, 8.0], [8.0, 8.0], [8.0, 0.0]).map_err(|e| format!("{e:?}"))?;
    builder.line_to([8.0, -2.0]).map_err(|e| format!("{e:?}"))?;
    builder.line_to([0.0, -2.0]).map_err(|e| format!("{e:?}"))?;
    builder.close_contour().map_err(|e| format!("{e:?}"))?;
    builder.build().map_err(|e| format!("{e:?}"))
}

/// Performs a curve-preserving boolean intersection at an explicit conversion scale.
pub fn curve_intersection(
    subject: &i_curve::FloatCurveShape<[f64; 2]>,
    clip: &i_curve::FloatCurveShape<[f64; 2]>,
    scale: f64,
) -> Result<(usize, f64, bool), String> {
    let overlay = FloatCurveOverlay::<[f64; 2], i32>::try_with_scale(subject, clip, scale)
        .map_err(|e| format!("curve conversion rejected: {e:?}"))?;
    let effective_scale = overlay.scale();
    let conversion = overlay.conversion_report();
    let has_degeneracies = conversion.has_degeneracies();
    let result = overlay.overlay(CurveOverlayRule::Intersect, CurveFillRule::NonZero);
    Ok((result.len(), effective_scale, has_degeneracies))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn concave_polygon_intersection_uses_actual_regions() {
        let u_shape = vec![vec![
            [0.0, 0.0], [10.0, 0.0], [10.0, 10.0],
            [7.0, 10.0], [7.0, 3.0], [3.0, 3.0],
            [3.0, 10.0], [0.0, 10.0],
        ]];
        let bridge = vec![vec![
            [4.0, 5.0], [6.0, 5.0], [6.0, 6.0], [4.0, 6.0],
        ]];
        let result = polygon_intersection(&u_shape, &bridge, 1_000.0).unwrap();
        assert!(!result, "bridge lies entirely in the U-shaped void");
    }

    #[test]
    fn overlapping_concave_polygon_produces_intersection() {
        let l_shape = vec![vec![
            [0.0, 0.0], [8.0, 0.0], [8.0, 2.0],
            [2.0, 2.0], [2.0, 8.0], [0.0, 8.0],
        ]];
        let square = vec![vec![
            [1.0, 1.0], [4.0, 1.0], [4.0, 4.0], [1.0, 4.0],
        ]];
        let result = polygon_intersection(&l_shape, &square, 10_000.0).unwrap();
        assert!(result);
    }

    #[test]
    fn hole_remains_empty_for_intersection_inside_its_void() {
        let ringed_part = vec![
            vec![[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0]],
            vec![[3.0, 3.0], [7.0, 3.0], [7.0, 7.0], [3.0, 7.0]],
        ];
        let inside_hole = vec![vec![
            [4.0, 4.0], [6.0, 4.0], [6.0, 6.0], [4.0, 6.0],
        ]];
        let result = polygon_intersection(&ringed_part, &inside_hole, 10_000.0).unwrap();
        assert!(!result, "a hole must not be treated as filled material");
    }

    #[test]
    fn touching_boundaries_are_distinguished_from_interior_overlap() {
        let left = vec![[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0]];
        let right = vec![[10.0, 0.0], [20.0, 0.0], [20.0, 10.0], [10.0, 10.0]];
        assert!(left.intersects(&right));
        assert!(left.touches(&right));
        assert!(!left.interiors_intersect(&right));
    }

    #[test]
    fn invalid_scale_is_rejected_before_provider_call() {
        let shape = vec![vec![[0.0, 0.0], [1.0, 0.0], [1.0, 1.0]]];
        assert!(polygon_intersection(&shape, &shape, f64::NAN).is_err());
        assert!(polygon_intersection(&shape, &shape, 0.0).is_err());
    }

    #[test]
    fn curve_boolean_overlay_accepts_cubic_segments_and_explicit_scale() {
        let subject = cubic_lobed_shape().unwrap();
        let mut clip_builder = CurveBuilder::new();
        clip_builder.move_to([3.0_f64, -1.0]).unwrap()
            .line_to([9.0, -1.0]).unwrap()
            .line_to([9.0, 5.0]).unwrap()
            .line_to([3.0, 5.0]).unwrap()
            .close_contour().unwrap();
        let clip = clip_builder.build().unwrap();
        let (shape_count, effective_scale, has_degeneracies) = curve_intersection(&subject, &clip, 10_000.0).unwrap();
        assert!(shape_count > 0);
        assert_eq!(effective_scale, 10_000.0);
        assert!(!has_degeneracies);
    }
}
