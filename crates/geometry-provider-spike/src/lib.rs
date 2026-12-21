//! Isolated, non-production provider spike. Curve-kernel types stay internal to this experiment.

use i_curve::{CurveBuilder, FillRule as CurveFillRule, FloatCurveOverlay, OverlayRule as CurveOverlayRule};
use i_curve::float::arc::{Ellipse, EllipticArc};
use i_overlay::core::fill_rule::FillRule;
use i_overlay::core::overlay_rule::OverlayRule;
use i_overlay::float::scale::{FixedScaleFloatOverlay, FixedScaleFloatRelate};
use i_overlay::float::relate::FloatRelate;
use i_overlay::mesh::float::outline::offset::OutlineOffset;
use i_overlay::mesh::float::style::{LineJoin, OutlineStyle};



#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum LoopRole { Outer, Inner }

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Bounds2 {
    pub min: [f64; 2],
    pub max: [f64; 2],
}

/// Computes bounds from finite coordinates. The caller supplies already-resolved contours.
pub fn region_bounds(contours: &[Vec<[f64; 2]>]) -> Result<Bounds2, String> {
    let mut bounds = Bounds2 {
        min: [f64::INFINITY, f64::INFINITY],
        max: [f64::NEG_INFINITY, f64::NEG_INFINITY],
    };
    let mut count = 0usize;
    for point in contours.iter().flatten() {
        if !point[0].is_finite() || !point[1].is_finite() {
            return Err("bounds input contains a non-finite coordinate".into());
        }
        bounds.min[0] = bounds.min[0].min(point[0]);
        bounds.min[1] = bounds.min[1].min(point[1]);
        bounds.max[0] = bounds.max[0].max(point[0]);
        bounds.max[1] = bounds.max[1].max(point[1]);
        count += 1;
    }
    if count == 0 { return Err("bounds input is empty".into()); }
    Ok(bounds)
}

/// Computes area from explicit CGM loop roles; it does not infer containment or loop ownership.
pub fn region_area_with_roles(
    contours: &[Vec<[f64; 2]>],
    roles: &[LoopRole],
) -> Result<f64, String> {
    if contours.is_empty() || contours.len() != roles.len() {
        return Err("each non-empty contour must have exactly one explicit loop role".into());
    }
    let bounds = region_bounds(contours)?;
    let origin = bounds.min;
    let mut total = 0.0_f64;
    for (contour, role) in contours.iter().zip(roles) {
        if contour.len() < 3 { return Err("area contour must contain at least three vertices".into()); }
        let mut twice_area = 0.0_f64;
        for i in 0..contour.len() {
            let a = [contour[i][0] - origin[0], contour[i][1] - origin[1]];
            let next = contour[(i + 1) % contour.len()];
            let b = [next[0] - origin[0], next[1] - origin[1]];
            if !a[0].is_finite() || !a[1].is_finite() || !b[0].is_finite() || !b[1].is_finite() {
                return Err("area calculation overflowed its local coordinate frame".into());
            }
            twice_area += a[0] * b[1] - b[0] * a[1];
        }
        let contribution = twice_area.abs() * 0.5;
        total += match role { LoopRole::Outer => contribution, LoopRole::Inner => -contribution };
    }
    if !total.is_finite() || total < 0.0 {
        return Err("explicit loop roles produce an invalid filled area".into());
    }
    Ok(total)
}

/// Applies only exact orthogonal quarter-turn rotations and translation; never mirrors or scales.
pub fn transform_quarter_turn(
    contours: &[Vec<[f64; 2]>],
    quarter_turns: u8,
    translation: [f64; 2],
) -> Result<Vec<Vec<[f64; 2]>>, String> {
    if quarter_turns > 3 || !translation[0].is_finite() || !translation[1].is_finite() {
        return Err("quarter-turn count or translation is invalid".into());
    }
    let mut result = Vec::with_capacity(contours.len());
    for contour in contours {
        let mut transformed = Vec::with_capacity(contour.len());
        for point in contour {
            if !point[0].is_finite() || !point[1].is_finite() {
                return Err("transform input contains a non-finite coordinate".into());
            }
            let rotated = match quarter_turns {
                0 => [point[0], point[1]],
                1 => [-point[1], point[0]],
                2 => [-point[0], -point[1]],
                3 => [point[1], -point[0]],
                _ => unreachable!(),
            };
            transformed.push([rotated[0] + translation[0], rotated[1] + translation[1]]);
        }
        result.push(transformed);
    }
    Ok(result)
}

type GridPoint = (i64, i64);

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum RegionRelation { InteriorOverlap, BoundaryTouch, Disjoint }

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct SeparationInterval {
    pub lower_bound: f64,
    pub upper_bound: f64,
    pub relation: RegionRelation,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ClearanceDecision { Meets, Violates, Indeterminate }

fn quantize_pair(
    a: &[Vec<[f64; 2]>],
    b: &[Vec<[f64; 2]>],
    scale: f64,
) -> Result<(Vec<Vec<GridPoint>>, Vec<Vec<GridPoint>>), String> {
    let mut min_x = f64::INFINITY;
    let mut min_y = f64::INFINITY;
    let mut max_x = f64::NEG_INFINITY;
    let mut max_y = f64::NEG_INFINITY;
    for point in a.iter().chain(b).flatten() {
        if !point[0].is_finite() || !point[1].is_finite() {
            return Err("distance input contains non-finite coordinates".into());
        }
        min_x = min_x.min(point[0]); min_y = min_y.min(point[1]);
        max_x = max_x.max(point[0]); max_y = max_y.max(point[1]);
    }
    let origin = [min_x, min_y];
    let extent = ((max_x - min_x).max(max_y - min_y)) * scale;
    if !extent.is_finite() || extent > i32::MAX as f64 {
        return Err("combined distance coordinate extent exceeds conservative i32 precision budget".into());
    }
    let convert = |contours: &[Vec<[f64; 2]>]| -> Result<Vec<Vec<GridPoint>>, String> {
        contours.iter().map(|contour| {
            contour.iter().map(|point| quantize_point(*point, origin, scale)).collect()
        }).collect()
    };
    Ok((convert(a)?, convert(b)?))
}

fn point_segment_distance_sq(p: GridPoint, a: GridPoint, b: GridPoint) -> f64 {
    let px = p.0 as f64; let py = p.1 as f64;
    let ax = a.0 as f64; let ay = a.1 as f64;
    let dx = (b.0 - a.0) as f64; let dy = (b.1 - a.1) as f64;
    let length_sq = dx * dx + dy * dy;
    if length_sq == 0.0 {
        return (px - ax) * (px - ax) + (py - ay) * (py - ay);
    }
    let t = (((px - ax) * dx + (py - ay) * dy) / length_sq).clamp(0.0, 1.0);
    let qx = ax + t * dx; let qy = ay + t * dy;
    (px - qx) * (px - qx) + (py - qy) * (py - qy)
}

/// Polygonal boundary separation with an explicit conservative error interval.
/// It is not an analytic-curve distance solver.
pub fn minimum_separation_interval(
    a: &[Vec<[f64; 2]>],
    b: &[Vec<[f64; 2]>],
    scale: f64,
    source_error_a: f64,
    source_error_b: f64,
) -> Result<SeparationInterval, String> {
    validate_polygon_input(a, scale)?;
    validate_polygon_input(b, scale)?;
    if !source_error_a.is_finite() || source_error_a < 0.0
        || !source_error_b.is_finite() || source_error_b < 0.0 {
        return Err("source approximation errors must be finite and non-negative".into());
    }
    if polygon_intersection(&a.to_vec(), &b.to_vec(), scale)? {
        return Ok(SeparationInterval { lower_bound: 0.0, upper_bound: 0.0, relation: RegionRelation::InteriorOverlap });
    }
    let (qa, qb) = quantize_pair(a, b, scale)?;
    let max_extent = qa.iter().chain(qb.iter()).flatten()
        .flat_map(|p| [p.0.abs() as f64, p.1.abs() as f64])
        .fold(1.0_f64, f64::max);
    let floating_error = 32.0 * f64::EPSILON * max_extent / scale;
    let error = 2.0 / scale + source_error_a + source_error_b + floating_error;
    let mut minimum_sq = f64::INFINITY;
    for ca in &qa {
        for ia in 0..ca.len() {
            let a0 = ca[ia]; let a1 = ca[(ia + 1) % ca.len()];
            for cb in &qb {
                for ib in 0..cb.len() {
                    let b0 = cb[ib]; let b1 = cb[(ib + 1) % cb.len()];
                    if segments_intersect(a0, a1, b0, b1) {
                        return Ok(SeparationInterval { lower_bound: 0.0, upper_bound: error, relation: RegionRelation::BoundaryTouch });
                    }
                    minimum_sq = minimum_sq.min(point_segment_distance_sq(a0, b0, b1));
                    minimum_sq = minimum_sq.min(point_segment_distance_sq(a1, b0, b1));
                    minimum_sq = minimum_sq.min(point_segment_distance_sq(b0, a0, a1));
                    minimum_sq = minimum_sq.min(point_segment_distance_sq(b1, a0, a1));
                }
            }
        }
    }
    if !minimum_sq.is_finite() {
        return Err("minimum separation could not be determined".into());
    }
    let distance = minimum_sq.sqrt() / scale;
    Ok(SeparationInterval {
        lower_bound: (distance - error).max(0.0),
        upper_bound: distance + error,
        relation: RegionRelation::Disjoint,
    })
}

pub fn assess_clearance(interval: SeparationInterval, required: f64) -> Result<ClearanceDecision, String> {
    if !required.is_finite() || required < 0.0 {
        return Err("required clearance must be finite and non-negative".into());
    }
    match interval.relation {
        RegionRelation::InteriorOverlap => Ok(ClearanceDecision::Violates),
        RegionRelation::BoundaryTouch if interval.upper_bound < required =>
            Ok(ClearanceDecision::Violates),
        RegionRelation::BoundaryTouch => Ok(ClearanceDecision::Indeterminate),
        RegionRelation::Disjoint if required == 0.0 && interval.lower_bound > 0.0 =>
            Ok(ClearanceDecision::Meets),
        RegionRelation::Disjoint if required == 0.0 =>
            Ok(ClearanceDecision::Indeterminate),
        RegionRelation::Disjoint if interval.lower_bound >= required => Ok(ClearanceDecision::Meets),
        RegionRelation::Disjoint if interval.upper_bound < required => Ok(ClearanceDecision::Violates),
        RegionRelation::Disjoint => Ok(ClearanceDecision::Indeterminate),
    }
}


fn quantize_point(point: [f64; 2], origin: [f64; 2], scale: f64) -> Result<GridPoint, String> {
    let x = (point[0] - origin[0]) * scale;
    let y = (point[1] - origin[1]) * scale;
    if !x.is_finite() || !y.is_finite()
        || x.abs() > i64::MAX as f64 || y.abs() > i64::MAX as f64 {
        return Err("coordinate is non-finite or exceeds the preflight integer range".into());
    }
    Ok((x.round() as i64, y.round() as i64))
}

fn orient(a: GridPoint, b: GridPoint, c: GridPoint) -> i128 {
    (b.0 as i128 - a.0 as i128) * (c.1 as i128 - a.1 as i128)
        - (b.1 as i128 - a.1 as i128) * (c.0 as i128 - a.0 as i128)
}

fn on_segment(a: GridPoint, b: GridPoint, p: GridPoint) -> bool {
    orient(a, b, p) == 0
        && p.0 >= a.0.min(b.0) && p.0 <= a.0.max(b.0)
        && p.1 >= a.1.min(b.1) && p.1 <= a.1.max(b.1)
}

fn segments_intersect(a: GridPoint, b: GridPoint, c: GridPoint, d: GridPoint) -> bool {
    let o1 = orient(a, b, c);
    let o2 = orient(a, b, d);
    let o3 = orient(c, d, a);
    let o4 = orient(c, d, b);
    if o1 == 0 && on_segment(a, b, c) { return true; }
    if o2 == 0 && on_segment(a, b, d) { return true; }
    if o3 == 0 && on_segment(c, d, a) { return true; }
    if o4 == 0 && on_segment(c, d, b) { return true; }
    (o1 > 0) != (o2 > 0) && (o3 > 0) != (o4 > 0)
}

/// Conservative adapter preflight on the exact grid supplied to iOverlay.
/// This is not a replacement for full CGM topology validation.
fn validate_polygon_input(contours: &[Vec<[f64; 2]>], scale: f64) -> Result<(), String> {
    if !scale.is_finite() || scale <= 0.0 {
        return Err("scale must be finite and positive".into());
    }
    if contours.is_empty() {
        return Err("region must contain at least one contour".into());
    }
    let mut min_x = f64::INFINITY;
    let mut min_y = f64::INFINITY;
    let mut max_x = f64::NEG_INFINITY;
    let mut max_y = f64::NEG_INFINITY;
    for point in contours.iter().flatten() {
        if !point[0].is_finite() || !point[1].is_finite() {
            return Err("coordinates must be finite".into());
        }
        min_x = min_x.min(point[0]);
        min_y = min_y.min(point[1]);
        max_x = max_x.max(point[0]);
        max_y = max_y.max(point[1]);
    }
    let origin = [min_x, min_y];
    let scaled_width = (max_x - min_x) * scale;
    let scaled_height = (max_y - min_y) * scale;
    if !scaled_width.is_finite() || !scaled_height.is_finite()
        || scaled_width > i32::MAX as f64 || scaled_height > i32::MAX as f64 {
        return Err("normalized coordinate extent exceeds the conservative i32 precision budget".into());
    }
    let mut quantized: Vec<Vec<GridPoint>> = Vec::with_capacity(contours.len());
    for contour in contours {
        if contour.len() < 3 {
            return Err("contour must contain at least three vertices".into());
        }
        let points = contour.iter().map(|p| quantize_point(*p, origin, scale)).collect::<Result<Vec<_>, _>>()?;
        if points.first() == points.last() {
            return Err("contour repeats its first vertex; closure is implicit and zero-length edge is forbidden".into());
        }
        for i in 0..points.len() {
            let a = points[i];
            let b = points[(i + 1) % points.len()];
            if a == b {
                return Err("contour contains a zero-length edge after precision-grid quantization".into());
            }
        }
        let twice_area: i128 = (0..points.len()).map(|i| {
            let a = points[i];
            let b = points[(i + 1) % points.len()];
            a.0 as i128 * b.1 as i128 - b.0 as i128 * a.1 as i128
        }).sum();
        if twice_area == 0 {
            return Err("contour has zero signed area on the selected precision grid".into());
        }
        quantized.push(points);
    }

    for ci in 0..quantized.len() {
        for ei in 0..quantized[ci].len() {
            let a = quantized[ci][ei];
            let b = quantized[ci][(ei + 1) % quantized[ci].len()];
            for cj in ci..quantized.len() {
                let start = if cj == ci { ei + 1 } else { 0 };
                for ej in start..quantized[cj].len() {
                    if ci == cj {
                        let count = quantized[ci].len();
                        if ej == ei + 1 || (ei == 0 && ej == count - 1) { continue; }
                    }
                    let c = quantized[cj][ej];
                    let d = quantized[cj][(ej + 1) % quantized[cj].len()];
                    if segments_intersect(a, b, c, d) {
                        return Err("contours self-intersect, touch or overlap on the selected precision grid".into());
                    }
                }
            }
        }
    }
    Ok(())
}


/// Adds the winding precondition required by the candidate offset implementation.
/// Outer loops must be counter-clockwise; holes must be clockwise.
pub fn validate_polygon_input_with_roles(
    contours: &[Vec<[f64; 2]>],
    roles: &[LoopRole],
    scale: f64,
) -> Result<(), String> {
    validate_polygon_input(contours, scale)?;
    if roles.len() != contours.len() {
        return Err("every contour must have an explicit outer/inner role".into());
    }
    for (contour, role) in contours.iter().zip(roles) {
        let min_x = contour.iter().map(|p| p[0]).fold(f64::INFINITY, f64::min);
        let min_y = contour.iter().map(|p| p[1]).fold(f64::INFINITY, f64::min);
        let points = contour.iter()
            .map(|p| quantize_point(*p, [min_x, min_y], scale))
            .collect::<Result<Vec<_>, _>>()?;
        let twice_area: i128 = (0..points.len()).map(|i| {
            let a = points[i];
            let b = points[(i + 1) % points.len()];
            a.0 as i128 * b.1 as i128 - b.0 as i128 * a.1 as i128
        }).sum();
        match role {
            LoopRole::Outer if twice_area <= 0 =>
                return Err("outer loop must be counter-clockwise on the selected precision grid".into()),
            LoopRole::Inner if twice_area >= 0 =>
                return Err("inner loop must be clockwise on the selected precision grid".into()),
            _ => {}
        }
    }
    Ok(())
}

/// Intersects two polygonal shapes using a pinned iOverlay precision scale.
pub fn polygon_intersection(
    subject: &Vec<Vec<[f64; 2]>>,
    clip: &Vec<Vec<[f64; 2]>>,
    scale: f64,
) -> Result<bool, String> {
    validate_polygon_input(subject, scale)?;
    validate_polygon_input(clip, scale)?;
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


pub fn expanded_region_intersects_with_roles(
    subject: &[Vec<[f64; 2]>],
    roles: &[LoopRole],
    candidate: &[Vec<[f64; 2]>],
    required_clearance: f64,
    scale: f64,
) -> Result<bool, String> {
    validate_polygon_input_with_roles(subject, roles, scale)?;
    expanded_region_intersects(&subject.to_vec(), &candidate.to_vec(), required_clearance, scale)
}

/// Builds a small closed curve shape for the analytic-curve provider smoke tests.
fn cubic_lobed_shape() -> Result<i_curve::FloatCurveShape<[f64; 2]>, String> {
    let mut builder = CurveBuilder::new();
    builder.move_to([0.0_f64, 0.0]).map_err(|e| format!("{e:?}"))?;
    builder.cubic_to([0.0, 8.0], [8.0, 8.0], [8.0, 0.0]).map_err(|e| format!("{e:?}"))?;
    builder.line_to([8.0, -2.0]).map_err(|e| format!("{e:?}"))?;
    builder.line_to([0.0, -2.0]).map_err(|e| format!("{e:?}"))?;
    builder.close_contour().map_err(|e| format!("{e:?}"))?;
    builder.build().map_err(|e| format!("{e:?}"))
}

/// Builds a closed full-circle or ellipse curve for the analytic arc smoke test.
fn full_ellipse_shape(radius_x: f64, radius_y: f64) -> Result<i_curve::FloatCurveShape<[f64; 2]>, String> {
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
fn curve_intersection(
    subject: &i_curve::FloatCurveShape<[f64; 2]>,
    clip: &i_curve::FloatCurveShape<[f64; 2]>,
    scale: f64,
) -> Result<(usize, f64, bool), String> {
    let overlay = FloatCurveOverlay::<[f64; 2], i32>::try_with_scale(subject, clip, scale)
        .map_err(|e| format!("curve conversion rejected: {e:?}"))?;
    let effective_scale = overlay.scale();
    let conversion = overlay.conversion_report();
    let has_degeneracies = conversion.has_degeneracies();
    if has_degeneracies {
        return Ok((0, effective_scale, true));
    }
    let result = overlay.overlay(CurveOverlayRule::Intersect, CurveFillRule::NonZero);
    Ok((result.len(), effective_scale, false))
}


/// Strict curve overlay result: any topology change during precision conversion is rejected.
pub fn curve_intersection_checked(
    subject: &i_curve::FloatCurveShape<[f64; 2]>,
    clip: &i_curve::FloatCurveShape<[f64; 2]>,
    scale: f64,
) -> Result<(usize, f64), String> {
    let (shape_count, effective_scale, has_degeneracies) = curve_intersection(subject, clip, scale)?;
    if has_degeneracies {
        return Err("curve conversion reported collapsed or degenerate topology on the selected precision grid".into());
    }
    Ok((shape_count, effective_scale))
}

#[cfg(test)]
mod tests {
    use super::*;








    #[test]
    fn zero_clearance_does_not_accept_grid_ambiguous_gap() {
        let a = vec![vec![[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]]];
        let b = vec![vec![[1.0001, 0.0], [2.0001, 0.0], [2.0001, 1.0], [1.0001, 1.0]]];
        let interval = minimum_separation_interval(&a, &b, 1_000.0, 0.0, 0.0).unwrap();
        assert_eq!(assess_clearance(interval, 0.0).unwrap(), ClearanceDecision::Indeterminate);

        let exact_gap = minimum_separation_interval(&a, b.as_slice(), 1_000.0, 0.0, 0.0).unwrap();
        assert_eq!(assess_clearance(exact_gap, 0.0).unwrap(), ClearanceDecision::Indeterminate);
    }

    #[test]
    fn touching_with_source_error_is_indeterminate_even_at_zero_clearance() {
        let a = vec![vec![[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]]];
        let b = vec![vec![[1.0, 0.0], [2.0, 0.0], [2.0, 1.0], [1.0, 1.0]]];
        let interval = minimum_separation_interval(&a, &b, 1_000.0, 0.1, 0.1).unwrap();
        assert_eq!(interval.relation, RegionRelation::BoundaryTouch);
        assert_eq!(assess_clearance(interval, 0.0).unwrap(), ClearanceDecision::Indeterminate);
    }

    #[test]
    fn separation_interval_drives_conservative_clearance_decisions() {
        let a = vec![vec![[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0]]];
        let b = vec![vec![[12.0, 0.0], [22.0, 0.0], [22.0, 10.0], [12.0, 10.0]]];
        let interval = minimum_separation_interval(&a, &b, 1_000.0, 0.0, 0.0).unwrap();
        assert_eq!(interval.relation, RegionRelation::Disjoint);
        assert!(interval.lower_bound < 2.0 && interval.upper_bound > 2.0);
        assert_eq!(assess_clearance(interval, 1.9).unwrap(), ClearanceDecision::Meets);
        assert_eq!(assess_clearance(interval, 2.1).unwrap(), ClearanceDecision::Violates);
        assert_eq!(assess_clearance(interval, 2.0).unwrap(), ClearanceDecision::Indeterminate);
    }

    #[test]
    fn separation_inside_a_hole_measures_to_the_hole_wall() {
        let ringed = vec![
            vec![[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0]],
            vec![[3.0, 3.0], [3.0, 7.0], [7.0, 7.0], [7.0, 3.0]],
        ];
        let in_hole = vec![vec![[4.0, 4.0], [6.0, 4.0], [6.0, 6.0], [4.0, 6.0]]];
        let interval = minimum_separation_interval(&ringed, &in_hole, 1_000.0, 0.0, 0.0).unwrap();
        assert_eq!(interval.relation, RegionRelation::Disjoint);
        assert!(interval.lower_bound < 1.0 && interval.upper_bound > 1.0);
    }

    #[test]
    fn separation_reports_touch_and_interior_overlap_distinctly() {
        let a = vec![vec![[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]]];
        let touching = vec![vec![[1.0, 0.0], [2.0, 0.0], [2.0, 1.0], [1.0, 1.0]]];
        let overlapping = vec![vec![[0.5, 0.0], [1.5, 0.0], [1.5, 1.0], [0.5, 1.0]]];
        let touch = minimum_separation_interval(&a, &touching, 1_000.0, 0.0, 0.0).unwrap();
        let overlap = minimum_separation_interval(&a, &overlapping, 1_000.0, 0.0, 0.0).unwrap();
        assert_eq!(touch.relation, RegionRelation::BoundaryTouch);
        assert_eq!(overlap.relation, RegionRelation::InteriorOverlap);
        assert_eq!(assess_clearance(touch, 0.0).unwrap(), ClearanceDecision::Indeterminate);
        assert_eq!(assess_clearance(touch, 0.1).unwrap(), ClearanceDecision::Violates);
        assert_eq!(assess_clearance(overlap, 0.0).unwrap(), ClearanceDecision::Violates);
    }

    #[test]
    fn source_approximation_error_widens_separation_interval() {
        let a = vec![vec![[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0]]];
        let b = vec![vec![[12.0, 0.0], [22.0, 0.0], [22.0, 10.0], [12.0, 10.0]]];
        let exactish = minimum_separation_interval(&a, &b, 1_000.0, 0.0, 0.0).unwrap();
        let approximate = minimum_separation_interval(&a, &b, 1_000.0, 0.1, 0.1).unwrap();
        assert!(approximate.lower_bound < exactish.lower_bound);
        assert!(approximate.upper_bound > exactish.upper_bound);
        assert_eq!(assess_clearance(approximate, 1.9).unwrap(), ClearanceDecision::Indeterminate);
    }

    #[test]
    fn offset_preflight_requires_explicit_loop_roles_and_winding() {
        let outer = vec![[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0]];
        let hole_clockwise = vec![[3.0, 3.0], [3.0, 7.0], [7.0, 7.0], [7.0, 3.0]];
        let hole_wrong_winding = vec![[3.0, 3.0], [7.0, 3.0], [7.0, 7.0], [3.0, 7.0]];
        assert!(validate_polygon_input_with_roles(
            &[outer.clone(), hole_clockwise], &[LoopRole::Outer, LoopRole::Inner], 1_000.0
        ).is_ok());
        assert!(validate_polygon_input_with_roles(
            &[outer, hole_wrong_winding], &[LoopRole::Outer, LoopRole::Inner], 1_000.0
        ).is_err());
    }

    #[test]
    fn curve_builder_rejects_open_contours() {
        let mut builder = CurveBuilder::new();
        builder.move_to([0.0_f64, 0.0]).unwrap()
            .line_to([2.0, 0.0]).unwrap()
            .line_to([2.0, 2.0]).unwrap();
        assert!(builder.build().is_err());
    }


    #[test]
    fn curve_conversion_degeneracy_is_not_accepted_as_success() {
        let mut tiny_builder = CurveBuilder::new();
        tiny_builder.move_to([0.0_f64, 0.0]).unwrap()
            .line_to([0.00004, 0.0]).unwrap()
            .line_to([0.00004, 0.00004]).unwrap()
            .line_to([0.0, 0.00004]).unwrap()
            .close_contour().unwrap();
        let tiny = tiny_builder.build().unwrap();

        let mut clip_builder = CurveBuilder::new();
        clip_builder.move_to([-1.0_f64, -1.0]).unwrap()
            .line_to([1.0, -1.0]).unwrap()
            .line_to([1.0, 1.0]).unwrap()
            .line_to([-1.0, 1.0]).unwrap()
            .close_contour().unwrap();
        let clip = clip_builder.build().unwrap();

        let (_, _, has_degeneracies) = curve_intersection(&tiny, &clip, 1_000.0).unwrap();
        assert!(has_degeneracies);
        assert!(curve_intersection_checked(&tiny, &clip, 1_000.0).is_err());
    }

    #[test]
    fn bounds_and_area_respect_explicit_outer_and_hole_roles() {
        let contours = vec![
            vec![[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0]],
            vec![[3.0, 3.0], [3.0, 7.0], [7.0, 7.0], [7.0, 3.0]],
        ];
        let bounds = region_bounds(&contours).unwrap();
        assert_eq!(bounds.min, [0.0, 0.0]);
        assert_eq!(bounds.max, [10.0, 10.0]);
        assert_eq!(region_area_with_roles(&contours, &[LoopRole::Outer, LoopRole::Inner]).unwrap(), 84.0);
    }

    #[test]
    fn quarter_turn_transform_round_trips_without_mirroring() {
        let source = vec![vec![[1.0, 2.0], [4.0, 2.0], [4.0, 5.0], [1.0, 5.0]]];
        let rotated = transform_quarter_turn(&source, 1, [0.0, 0.0]).unwrap();
        assert_eq!(rotated[0][0], [-2.0, 1.0]);
        let restored = transform_quarter_turn(&rotated, 3, [0.0, 0.0]).unwrap();
        assert_eq!(restored, source);
    }

    #[test]
    fn containment_distinguishes_material_from_hole() {
        let ringed = vec![
            vec![[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0]],
            vec![[3.0, 3.0], [3.0, 7.0], [7.0, 7.0], [7.0, 3.0]],
        ];
        let in_hole = vec![vec![[4.0, 4.0], [6.0, 4.0], [6.0, 6.0], [4.0, 6.0]]];
        let in_material = vec![vec![[1.0, 1.0], [2.0, 1.0], [2.0, 2.0], [1.0, 2.0]]];
        assert!(!in_hole.within_with_fixed_scale(&ringed, 1_000.0).unwrap());
        assert!(in_material.within_with_fixed_scale(&ringed, 1_000.0).unwrap());
    }

    #[test]
    fn clearance_offset_closes_narrow_concave_neck_conservatively() {
        let u_shape = vec![vec![
            [0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [6.0, 10.0],
            [6.0, 2.0], [4.0, 2.0], [4.0, 10.0], [0.0, 10.0],
        ]];
        let candidate_in_neck = vec![vec![
            [4.5, 5.0], [5.5, 5.0], [5.5, 6.0], [4.5, 6.0],
        ]];
        assert!(expanded_region_intersects_with_roles(&u_shape, &[LoopRole::Outer], &candidate_in_neck, 1.1, 10_000.0).unwrap());
    }

    #[test]
    fn nested_island_is_filled_under_even_odd_topology() {
        let nested = vec![
            vec![[0.0, 0.0], [20.0, 0.0], [20.0, 20.0], [0.0, 20.0]],
            vec![[4.0, 4.0], [4.0, 16.0], [16.0, 16.0], [16.0, 4.0]],
            vec![[7.0, 7.0], [13.0, 7.0], [13.0, 13.0], [7.0, 13.0]],
        ];
        let in_island = vec![vec![[8.0, 8.0], [12.0, 8.0], [12.0, 12.0], [8.0, 12.0]]];
        assert!(polygon_intersection(&nested, &in_island, 1_000.0).unwrap());
    }

    #[test]
    fn large_translated_coordinates_remain_within_fixed_grid_budget() {
        let shift = 1_000_000_000_000.0;
        let subject = vec![vec![
            [shift, shift], [shift + 10.0, shift],
            [shift + 10.0, shift + 10.0], [shift, shift + 10.0],
        ]];
        let clip = vec![vec![
            [shift + 5.0, shift + 5.0], [shift + 15.0, shift + 5.0],
            [shift + 15.0, shift + 15.0], [shift + 5.0, shift + 15.0],
        ]];
        assert!(polygon_intersection(&subject, &clip, 10_000.0).unwrap());
    }


    #[test]
    fn normalized_extent_overflow_is_rejected_before_provider_call() {
        let huge = vec![vec![
            [0.0, 0.0], [1_000_000.0, 0.0],
            [1_000_000.0, 1_000_000.0], [0.0, 1_000_000.0],
        ]];
        assert!(validate_polygon_input(&huge, 10_000.0).is_err());
    }

    #[test]
    fn preflight_rejects_self_intersection_and_zero_area() {
        let bow_tie = vec![vec![[0.0, 0.0], [4.0, 4.0], [0.0, 4.0], [4.0, 0.0]]];
        assert!(validate_polygon_input(&bow_tie, 1_000.0).is_err());
    }

    #[test]
    fn preflight_rejects_non_finite_and_grid_collapsed_edges() {
        let non_finite = vec![vec![[0.0, 0.0], [f64::NAN, 1.0], [1.0, 0.0]]];
        assert!(validate_polygon_input(&non_finite, 1_000.0).is_err());

        let collapsed = vec![vec![
            [0.0, 0.0], [0.0004, 0.0], [0.0004, 1.0], [0.0, 1.0],
        ]];
        assert!(validate_polygon_input(&collapsed, 1_000.0).is_err());
    }

    #[test]
    fn preflight_rejects_explicit_duplicate_closure_vertex() {
        let repeated = vec![vec![
            [0.0, 0.0], [4.0, 0.0], [4.0, 4.0], [0.0, 4.0], [0.0, 0.0],
        ]];
        assert!(validate_polygon_input(&repeated, 1_000.0).is_err());
    }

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
        assert!(!expanded_region_intersects_with_roles(&ringed_part, &[LoopRole::Outer, LoopRole::Inner], &safe_core, 1.0, 10_000.0).unwrap());
        assert!(expanded_region_intersects_with_roles(&ringed_part, &[LoopRole::Outer, LoopRole::Inner], &too_close_to_hole_wall, 1.0, 10_000.0).unwrap());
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

    #[test]
    fn acute_corner_offset_uses_bounded_miter_and_remains_conservative() {
        let acute = vec![vec![
            [0.0, 0.0], [10.0, 0.0], [0.2, 0.2],
        ]];
        let near_tip = vec![vec![
            [-0.08, 0.08], [-0.04, 0.08], [-0.04, 0.12], [-0.08, 0.12],
        ]];
        assert!(expanded_region_intersects(&acute, &near_tip, 0.1, 10_000.0).unwrap());

        let distant = vec![vec![
            [-0.5, 0.5], [-0.4, 0.5], [-0.4, 0.6], [-0.5, 0.6],
        ]];
        assert!(!expanded_region_intersects(&acute, &distant, 0.1, 10_000.0).unwrap());
    }

    #[test]
    fn offset_handles_disconnected_material_components_independently() {
        let components = vec![
            vec![[0.0, 0.0], [4.0, 0.0], [4.0, 4.0], [0.0, 4.0]],
            vec![[10.0, 0.0], [14.0, 0.0], [14.0, 4.0], [10.0, 4.0]],
        ];
        let near_second = vec![vec![
            [14.5, 1.0], [15.0, 1.0], [15.0, 2.0], [14.5, 2.0],
        ]];
        assert!(expanded_region_intersects(&components, &near_second, 0.6, 10_000.0).unwrap());
        let far_away = vec![vec![
            [20.0, 1.0], [21.0, 1.0], [21.0, 2.0], [20.0, 2.0],
        ]];
        assert!(!expanded_region_intersects(&components, &far_away, 0.6, 10_000.0).unwrap());
    }

}
