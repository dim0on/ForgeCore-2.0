//! Isolated, non-production provider spike. No provider-native types escape this crate.

use i_curve::{CurveBuilder, FillRule as CurveFillRule, FloatCurveOverlay, OverlayRule as CurveOverlayRule};
use i_curve::float::arc::{Ellipse, EllipticArc};
use i_overlay::core::fill_rule::FillRule;
use i_overlay::core::overlay_rule::OverlayRule;
use i_overlay::float::scale::FixedScaleFloatOverlay;
use i_overlay::float::relate::FloatRelate;
use i_overlay::mesh::float::outline::offset::OutlineOffset;
use i_overlay::mesh::float::style::{LineJoin, OutlineStyle};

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

/// Conservatively expands a polygon and checks whether it reaches a second polygon.
pub fn expanded_region_intersects(
    subject: &Vec<Vec<[f64; 2]>>,
    candidate: &Vec<Vec<[f64; 2]>>,
    required_clearance: f64,
    scale: f64,
) -> Result<bool, String> {
    if !required_clearance.is_finite() || required_clearance < 0.0 {
        return Err("required clearance must be finite and non-negative".into());
    }
    let style = OutlineStyle::new(required_clearance)
        .line_join(LineJoin::Miter(2.0));
    let expanded = subject
        .outline_fixed_scale_as::<i64>(&style, scale)
        .map_err(|error| format!("fixed-scale offset rejected: {error:?}"))?;
    for expanded_shape in expanded {
        if polygon_intersection(&expanded_shape, candidate, scale)? {
            return Ok(true);
        }
    }
    Ok(false)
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

/// Builds a closed full-circle or ellipse curve for the analytic arc smoke test.
pub fn full_ellipse_shape(radius_x: f64, radius_y: f64) -> Result<i_curve::FloatCurveShape<[f64; 2]>, String> {
    let arc = EllipticArc {
        ellipse: Ellipse {
            center: [0.0, 0.0],
            radius_x,
            radius_y,
            rotation: 0.35,
        },
        start_angle: 0.0,
        sweep_angle: std::f64::consts::TAU,
    };
    arc.validate().map_err(|e| format!("{e:?}"))?;
    let mut builder = CurveBuilder::new();
    builder.move_to(arc.start_point()).map_err(|e| format!("{e:?}"))?;
    builder.arc_to(arc).map_err(|e| format!("{e:?}"))?;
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
            vec![[3.0, 3.0], [3.0, 7.0], [7.0, 7.0], [7.0, 3.0]],
        ];
        let inside_hole = vec![vec![
            [4.0, 4.0], [6.0, 4.0], [6.0, 6.0], [4.0, 6.0],
        ]];
        let result = polygon_intersection(&ringed_part, &inside_hole, 10_000.0).unwrap();
        assert!(!result, "a hole must not be treated as filled material");
    }

    #[test]
    fn clearance_offset_rejects_too_close_parts_and_accepts_safe_gap() {
        let first = vec![vec![
            [0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0],
        ]];
        let too_close = vec![vec![
            [11.0, 0.0], [21.0, 0.0], [21.0, 10.0], [11.0, 10.0],
        ]];
        let safe_gap = vec![vec![
            [13.0, 0.0], [23.0, 0.0], [23.0, 10.0], [13.0, 10.0],
        ]];
        assert!(expanded_region_intersects(&first, &too_close, 2.0, 10_000.0).unwrap());
        assert!(!expanded_region_intersects(&first, &safe_gap, 2.0, 10_000.0).unwrap());
    }

    #[test]
    fn offset_expands_material_into_holes_without_filling_the_safe_core() {
        let ringed_part = vec![
            vec![[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0]],
            vec![[3.0, 3.0], [3.0, 7.0], [7.0, 7.0], [7.0, 3.0]],
        ];
        let safe_core = vec![vec![
            [4.5, 4.5], [5.5, 4.5], [5.5, 5.5], [4.5, 5.5],
        ]];
        let too_close_to_hole_wall = vec![vec![
            [3.5, 4.5], [4.5, 4.5], [4.5, 5.5], [3.5, 5.5],
        ]];
        assert!(!expanded_region_intersects(&ringed_part, &safe_core, 1.0, 10_000.0).unwrap());
        assert!(expanded_region_intersects(&ringed_part, &too_close_to_hole_wall, 1.0, 10_000.0).unwrap());
    }

    #[test]
    fn clearance_threshold_is_checked_on_both_sides_of_the_fixed_grid_boundary() {
        let first = vec![vec![
            [0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0],
        ]];
        let just_below = vec![vec![
            [11.9999, 0.0], [21.9999, 0.0], [21.9999, 10.0], [11.9999, 10.0],
        ]];
        let exact = vec![vec![
            [12.0, 0.0], [22.0, 0.0], [22.0, 10.0], [12.0, 10.0],
        ]];
        let just_above = vec![vec![
            [12.0001, 0.0], [22.0001, 0.0], [22.0001, 10.0], [12.0001, 10.0],
        ]];
        assert!(expanded_region_intersects(&first, &just_below, 2.0, 10_000.0).unwrap());
        assert!(!expanded_region_intersects(&first, &exact, 2.0, 10_000.0).unwrap());
        assert!(!expanded_region_intersects(&first, &just_above, 2.0, 10_000.0).unwrap());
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
    fn fixed_scale_decisions_are_repeatable() {
        let first = vec![vec![
            [0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [7.0, 10.0],
            [7.0, 3.0], [3.0, 3.0], [3.0, 10.0], [0.0, 10.0],
        ]];
        let candidate = vec![vec![
            [2.0, 5.0], [8.0, 5.0], [8.0, 6.0], [2.0, 6.0],
        ]];
        let outcomes = (0..32)
            .map(|_| polygon_intersection(&first, &candidate, 10_000.0).unwrap())
            .collect::<Vec<_>>();
        assert!(outcomes.iter().all(|value| *value == outcomes[0]));
    }

    #[test]
    fn invalid_scale_is_rejected_before_provider_call() {
        let shape = vec![vec![[0.0, 0.0], [1.0, 0.0], [1.0, 1.0]]];
        assert!(polygon_intersection(&shape, &shape, f64::NAN).is_err());
        assert!(polygon_intersection(&shape, &shape, 0.0).is_err());
    }

    #[test]
    fn curve_boolean_overlay_preserves_circular_and_elliptic_arc_inputs() {
        let clip = {
            let mut builder = CurveBuilder::new();
            builder.move_to([-1.0_f64, -1.0]).unwrap()
                .line_to([1.0, -1.0]).unwrap()
                .line_to([1.0, 1.0]).unwrap()
                .line_to([-1.0, 1.0]).unwrap()
                .close_contour().unwrap();
            builder.build().unwrap()
        };
        for (rx, ry) in [(5.0, 5.0), (5.0, 2.5)] {
            let subject = full_ellipse_shape(rx, ry).unwrap();
            let (shape_count, effective_scale, has_degeneracies) =
                curve_intersection(&subject, &clip, 10_000.0).unwrap();
            assert!(shape_count > 0);
            assert_eq!(effective_scale, 10_000.0);
            assert!(!has_degeneracies);
        }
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
