"""Offline arithmetic exercises. Only the supplied fictional numeric envelope is checked."""
import inspect
import json
from pathlib import Path

RULES = {
    "recover-bus-headway-regularity": (
        lambda first_departure, middle_departure, last_departure: (abs(2 * middle_departure - first_departure - last_departure))
        if first_departure < middle_departure < last_departure else None),
    "locate-inverted-station-dwell": (
        lambda arrival, departure: (max(0, arrival - departure))),
    "size-a-repeating-shuttle-fleet": (
        lambda round_trip_s, layover_s, headway_s, vehicles: (max(0, (round_trip_s + layover_s + headway_s - 1) // headway_s - vehicles))
        if headway_s > 0 and round_trip_s > 0 else None),
    "find-uncovered-station-pathway-time": (
        lambda walk_s, lift_wait_s, buffer_s, posted_s: (max(0, walk_s + lift_wait_s + buffer_s - posted_s))),
    "count-missing-frequency-departures": (
        lambda start, end_exclusive, interval, listed_trips: (abs((end_exclusive - start + interval - 1) // interval - listed_trips))
        if end_exclusive > start and interval > 0 else None),
    "detect-broken-block-continuity": (
        lambda prior_finish, relocation_s, next_start: (max(0, prior_finish + relocation_s - next_start))),
    "measure-first-train-station-access": (
        lambda door_open, boarding_lead_s, first_train: (max(0, door_open + boarding_lead_s - first_train))),
    "check-express-stop-spacing": (
        lambda prev_m, next_m, permitted_gap_m: (max(0, next_m - prev_m - permitted_gap_m))
        if next_m > prev_m else None),
    "audit-transit-distance-accumulation": (
        lambda segment_one_m, segment_two_m, start_marker_m, end_marker_m: (abs(end_marker_m - start_marker_m - segment_one_m - segment_two_m))
        if end_marker_m >= start_marker_m else None),
    "reconcile-passenger-load-at-terminus": (
        lambda inbound_count, boarding_count, alighting_count: (inbound_count + boarding_count - alighting_count)
        if inbound_count + boarding_count >= alighting_count else None),
    "forecast-reorder-point-breach": (
        lambda daily_units, lead_days, reserve_units, available_units: (max(0, daily_units * lead_days + reserve_units - available_units))),
    "estimate-storage-depletion-horizon": (
        lambda on_hand, daily_use, review_days: (max(0, review_days - on_hand // daily_use))
        if daily_use > 0 else None),
    "flag-expiring-stock-before-consumption": (
        lambda lot_units, days_left, daily_draw: (max(0, lot_units - days_left * daily_draw))
        if days_left > 0 else None),
    "separate-inventory-age-cohorts": (
        lambda total_units, recent_units, middle_units, stale_allowance: (max(0, total_units - recent_units - middle_units - stale_allowance))
        if recent_units + middle_units <= total_units else None),
    "quantify-substitution-conversion-loss": (
        lambda source_units, target_per_bundle, source_per_bundle, required_target: (max(0, required_target - source_units // source_per_bundle * target_per_bundle))
        if target_per_bundle * source_per_bundle > 0 else None),
    "measure-incomplete-stock-transfers": (
        lambda sent, accepted, documented_return, pending: (abs(sent - accepted - documented_return - pending))
        if accepted + documented_return <= sent else None),
    "test-minimum-display-facing": (
        lambda shelf_width_mm, item_width_mm, required_facings: (max(0, required_facings - shelf_width_mm // item_width_mm))
        if item_width_mm > 0 else None),
    "check-a-replenishment-bin-ceiling": (
        lambda full_trays, units_per_tray, loose_units, bin_ceiling: (max(0, full_trays * units_per_tray + loose_units - bin_ceiling))
        if units_per_tray > 0 else None),
    "assess-supplier-fill-reliability": (
        lambda requested_units, complete_units, minimum_percent: (max(0, (requested_units * minimum_percent + 99) // 100 - complete_units))
        if 0 < requested_units and complete_units <= requested_units and (minimum_percent <= 100) else None),
    "trace-opening-stock-continuity": (
        lambda prior_close, overnight_in, overnight_out, opening: (abs(prior_close + overnight_in - overnight_out - opening))
        if prior_close + overnight_in >= overnight_out else None),
    "resolve-competing-task-predecessors": (
        lambda design_finish_day, review_finish_day, lag_days, planned_start_day: (max(0, max(design_finish_day, review_finish_day) + lag_days - planned_start_day))),
    "detect-resource-overallocation": (
        lambda first_hours, second_hours, shared_hours, available_hours: (max(0, first_hours + second_hours - shared_hours - available_hours))
        if shared_hours <= min(first_hours, second_hours) else None),
    "budget-a-recurring-review-cadence": (
        lambda working_days, interval_days, minutes_per_review, allocated_min: (max(0, working_days // interval_days * minutes_per_review - allocated_min))
        if interval_days > 0 else None),
    "check-sprint-carryover-feasibility": (
        lambda carry_points, new_points, prior_velocity, reserve_points: (max(0, carry_points + new_points + reserve_points - prior_velocity))
        if reserve_points <= prior_velocity else None),
    "bound-project-buffer-consumption": (
        lambda buffer_used_days, buffer_days, completed_percent: (max(0, (100 * buffer_used_days + buffer_days - 1) // buffer_days - completed_percent))
        if 0 < buffer_days and completed_percent <= 100 else None),
    "check-a-staggered-launch-train": (
        lambda waves, spacing_days, final_soak_days, window_days: (max(0, (waves - 1) * spacing_days + final_soak_days - window_days))
        if waves > 0 else None),
    "expose-fragmented-work-time": (
        lambda slot_one_min, slot_two_min, required_contiguous_min: (max(0, required_contiguous_min - max(slot_one_min, slot_two_min)))
        if slot_one_min * slot_two_min > 0 else None),
    "estimate-queue-clearance-time": (
        lambda waiting, completed_per_day, arrivals_per_day, horizon_days: (max(0, (waiting + completed_per_day - arrivals_per_day - 1) // (completed_per_day - arrivals_per_day) - horizon_days))
        if completed_per_day > arrivals_per_day else None),
    "check-parallel-review-quorum": (
        lambda assigned, unavailable, conflicted, needed: (max(0, needed - (assigned - unavailable - conflicted)))
        if unavailable + conflicted <= assigned else None),
    "reconcile-the-project-work-breakdown": (
        lambda parent_hours, named_children_hours, coordination_hours, contingency_hours: (abs(parent_hours - named_children_hours - coordination_hours - contingency_hours))
        if named_children_hours <= parent_hours else None),
    "reconcile-ticket-scan-reentry": (
        lambda entry_scans, reentries, distinct_admissions: (abs(entry_scans - reentries - distinct_admissions))
        if entry_scans >= reentries else None),
    "find-orphan-companion-seats": (
        lambda paired_requests, companion_seats: (max(0, paired_requests - companion_seats))),
    "limit-a-timed-entry-wave": (
        lambda lanes, seconds_per_scan, window_minutes, bookings: (max(0, bookings - lanes * (60 * window_minutes // seconds_per_scan)))
        if seconds_per_scan > 0 and lanes > 0 else None),
    "reconstruct-ticket-pool-releases": (
        lambda reserved, converted, expired, still_held: (abs(reserved - converted - expired - still_held))
        if converted + expired <= reserved else None),
    "check-festival-pass-entitlements": (
        lambda passes, sessions_per_pass, redeemed, remaining_credits: (abs(passes * sessions_per_pass - redeemed - remaining_credits))
        if sessions_per_pass > 0 and passes * sessions_per_pass >= redeemed else None),
    "plan-badge-sheet-imposition": (
        lambda badges, columns, rows, sheets_ready: (max(0, (badges + columns * rows - 1) // (columns * rows) - sheets_ready))
        if columns * rows > 0 else None),
    "check-workshop-waitlist-promotion-volume": (
        lambda vacancies, confirmed_promotions, active_offers, waiting: (min(waiting, max(0, vacancies - confirmed_promotions - active_offers)))
        if vacancies >= confirmed_promotions + active_offers else None),
    "test-exhibitor-frontage-allocation": (
        lambda booths, width_cm, divider_cm, allocated_cm: (max(0, booths * width_cm + (booths - 1) * divider_cm - allocated_cm))
        if booths * width_cm > 0 else None),
    "match-reusable-cup-deposits-to-stock": (
        lambda issued_cups, returned_cups, broken_cups, outstanding_tokens: (abs(issued_cups - returned_cups - broken_cups - outstanding_tokens))
        if issued_cups >= returned_cups + broken_cups else None),
    "split-interpretation-receiver-demand": (
        lambda room_a, room_b, common_attendees, loaners: (max(0, room_a + room_b - common_attendees - loaners))
        if common_attendees <= min(room_a, room_b) else None),
    "audit-branching-question-leakage": (
        lambda eligible, answers: (max(0, answers - eligible))),
    "detect-missing-response-categories": (
        lambda eligible, named_choices, other_choices, intentional_skips: (eligible - named_choices - other_choices - intentional_skips)
        if named_choices + other_choices + intentional_skips <= eligible else None),
    "check-anonymity-release-threshold": (
        lambda group_size, excluded, local_minimum: (max(0, local_minimum - (group_size - excluded)))
        if group_size >= excluded and local_minimum > 0 else None),
    "reconcile-multiple-choice-selection-limits": (
        lambda respondents, limit_per_person, selections: (max(0, selections - respondents * limit_per_person))
        if limit_per_person > 0 else None),
    "test-panel-retention-target": (
        lambda baseline, retained, target_percent: (max(0, (baseline * target_percent + 99) // 100 - retained))
        if 0 < baseline and retained <= baseline and (target_percent <= 100) else None),
    "validate-reverse-coded-item-totals": (
        lambda responses, scale_max, original_sum, recoded_sum: (abs(responses * (scale_max + 1) - original_sum - recoded_sum))
        if scale_max > 0 and responses > 0 and (responses <= original_sum <= responses * scale_max) and (responses <= recoded_sum <= responses * scale_max) else None),
    "compare-weighted-response-shares": (
        lambda yes_weight, no_weight, reported_percent: (abs((100 * yes_weight + (yes_weight + no_weight) // 2) // (yes_weight + no_weight) - reported_percent))
        if yes_weight + no_weight > 0 and reported_percent <= 100 else None),
    "identify-excessive-questionnaire-burden": (
        lambda fixed_seconds, items, seconds_per_item, limit_seconds: (max(0, fixed_seconds + items * seconds_per_item - limit_seconds))),
    "reconcile-survey-disposition-codes": (
        lambda starts, completes, breaks, in_progress: (abs(starts - completes - breaks - in_progress))
        if starts >= completes + breaks else None),
    "audit-randomized-split-allocation": (
        lambda version_a, version_b, tolerance_count: (max(0, abs(version_a - version_b) - tolerance_count))),
    "estimate-library-hold-queue-cycles": (
        lambda holds, circulating_copies, loan_days, target_days: (max(0, (holds + circulating_copies - 1) // circulating_copies * loan_days - target_days))
        if circulating_copies * loan_days > 0 else None),
    "rebuild-overdue-renewal-dates": (
        lambda original_due_day, renewals, period_days, recorded_due_day: (abs(original_due_day + renewals * period_days - recorded_due_day))
        if period_days > 0 else None),
    "reconcile-book-drop-processing": (
        lambda opening_backlog, collected, checked_in, awaiting_sort: (abs(opening_backlog + collected - checked_in - awaiting_sort))
        if opening_backlog + collected >= checked_in else None),
    "spot-missing-serial-issue-numbers": (
        lambda first_issue, last_issue, distinct_received, joint_issue_pairs: (abs(last_issue - first_issue + 1 - distinct_received - joint_issue_pairs))
        if first_issue > 0 and last_issue >= first_issue and (joint_issue_pairs <= distinct_received) else None),
    "assess-reshelving-cart-backlog": (
        lambda unshelved_books, cart_slots, carts_available: (max(0, (unshelved_books + cart_slots - 1) // cart_slots - carts_available))
        if cart_slots > 0 else None),
    "check-reference-copy-protection": (
        lambda owned, on_loan, in_repair, protected: (max(0, protected - (owned - on_loan - in_repair)))
        if owned >= on_loan + in_repair else None),
    "balance-interlibrary-lending-reciprocity": (
        lambda borrowed, loaned, allowed_net: (max(0, borrowed - loaned - allowed_net))),
    "measure-collection-turnover-against-plan": (
        lambda opening_titles, closing_titles, annual_loans, target_turns: (max(0, ((opening_titles + closing_titles) * target_turns + 1) // 2 - annual_loans))
        if opening_titles + closing_titles > 0 else None),
    "plan-archive-box-shelf-expansion": (
        lambda new_boxes, box_mm, free_mm, extension_mm: (max(0, new_boxes * box_mm - free_mm - extension_mm))
        if box_mm > 0 else None),
    "detect-accession-register-holes": (
        lambda start_number, end_number, assigned, voided: (abs(end_number - start_number + 1 - assigned - voided))
        if start_number <= end_number else None),
    "detect-subtitle-drift-after-frame-conversion": (
        lambda frame, source_fps, target_fps, reported_ms: (abs(frame * 1000 // target_fps - reported_ms))
        if source_fps * target_fps > 0 and source_fps != target_fps else None),
    "find-mixed-subtitle-safe-area-overflow": (
        lambda screen_px, lower_margin_px, baseline_px, descender_px: (max(0, baseline_px + descender_px + lower_margin_px - screen_px))
        if screen_px > lower_margin_px else None),
    "test-two-line-subtitle-balance": (
        lambda upper_cells, lower_cells, allowed_gap: (max(0, abs(upper_cells - lower_cells) - allowed_gap))
        if upper_cells * lower_cells > 0 else None),
    "locate-karaoke-timing-residue": (
        lambda cue_ms, highlighted_cs, lead_ms: (abs(cue_ms - 10 * highlighted_cs - lead_ms))
        if cue_ms >= lead_ms else None),
    "check-subtitle-roll-up-retention": (
        lambda visible_rows, replacement_ms, minimum_read_ms: (max(0, minimum_read_ms - visible_rows * replacement_ms))
        if visible_rows * replacement_ms > 0 else None),
    "plan-caption-reel-joins": (
        lambda first_reel_ms, second_local_ms, overlap_ms, joined_ms: (abs(first_reel_ms + second_local_ms - overlap_ms - joined_ms))
        if overlap_ms <= first_reel_ms else None),
    "identify-forced-narrative-omissions": (
        lambda foreign_scenes, exempt_scenes, covered_scenes: (abs(foreign_scenes - exempt_scenes - covered_scenes))
        if foreign_scenes >= exempt_scenes else None),
    "bound-sign-translation-occlusion": (
        lambda sign_top_px, sign_bottom_px, cue_top_px, cue_bottom_px: (max(0, min(sign_bottom_px, cue_bottom_px) - max(sign_top_px, cue_top_px)))
        if sign_top_px < sign_bottom_px and cue_top_px < cue_bottom_px else None),
    "audit-subtitle-export-timestamp-rollover": (
        lambda hours, minutes, seconds, exported_seconds: (abs(3600 * hours + 60 * minutes + seconds - exported_seconds))
        if minutes < 60 and seconds < 60 else None),
    "budget-bilingual-subtitle-reading-rate": (
        lambda source_chars, target_chars, duration_ms, chars_per_s: (max(0, source_chars + target_chars - duration_ms * chars_per_s // 1000))
        if duration_ms * chars_per_s > 0 else None),
    "recover-a-meter-rollover-increment": (
        lambda modulus, opening, closing, logged_use: (abs(modulus - opening + closing - logged_use))
        if closing < opening < modulus else None),
    "separate-grid-imports-from-solar-use": (
        lambda generated, exported, imported, stated_load: (abs(generated - exported + imported - stated_load))
        if generated >= exported else None),
    "check-energy-interval-completeness": (
        lambda period_minutes, interval_minutes, reported_slots: (abs(period_minutes // interval_minutes - reported_slots))
        if interval_minutes > 0 and period_minutes > 0 and (period_minutes % interval_minutes == 0) else None),
    "normalize-building-heat-consumption": (
        lambda period_kwh, base_kwh, degree_days, benchmark_kwh_per_degree_day: (max(0, period_kwh - base_kwh - degree_days * benchmark_kwh_per_degree_day))
        if period_kwh >= base_kwh and degree_days > 0 else None),
    "test-a-demand-window-average": (
        lambda first_w, second_w, third_w, reference_w: (max(0, (first_w + second_w + third_w + 2) // 3 - reference_w))),
    "quantify-overnight-standby-drift": (
        lambda hours, observed_wh, reference_w, tolerance_wh: (max(0, observed_wh - hours * reference_w - tolerance_wh))
        if hours > 0 else None),
    "reconcile-renewable-allocation-shares": (
        lambda retired_kwh, site_one_kwh, site_two_kwh: (max(0, site_one_kwh + site_two_kwh - retired_kwh))),
    "check-submeter-residual-fraction": (
        lambda main, submeters, allowance_percent: (max(0, abs(main - submeters) - main * allowance_percent // 100))
        if main > 0 and allowance_percent <= 100 else None),
    "rebuild-time-of-use-buckets": (
        lambda peak, shoulder, off_peak, interval_sum: (abs(peak + shoulder + off_peak - interval_sum))),
    "check-energy-intensity-denominator": (
        lambda gross_units, rejects, total_wh, claimed_wh_per_good_unit: (max(0, total_wh - (gross_units - rejects) * claimed_wh_per_good_unit))
        if gross_units > rejects else None),
    "recover-rain-gauge-tip-totals": (
        lambda tips, micrometres_per_tip, reported_tenths_mm: (abs((tips * micrometres_per_tip + 50) // 100 - reported_tenths_mm))
        if micrometres_per_tip > 0 else None),
    "check-a-precipitation-trace-bound": (
        lambda measured_um, trace_count, max_trace_um, reported_um: (max(0, reported_um - measured_um - trace_count * max_trace_um, measured_um - reported_um))
        if max_trace_um > 0 else None),
    "locate-an-impossible-wet-spell": (
        lambda wet_days, longest_run_days, second_distinct_run_days: (max(0, longest_run_days + second_distinct_run_days - wet_days))
        if longest_run_days >= second_distinct_run_days else None),
    "check-rainfall-station-uptime": (
        lambda scheduled_hours, maintenance_hours, valid_hours, required_percent: (max(0, ((scheduled_hours - maintenance_hours) * required_percent + 99) // 100 - valid_hours))
        if scheduled_hours > maintenance_hours and valid_hours <= scheduled_hours - maintenance_hours and (required_percent <= 100) else None),
    "bound-an-accumulated-storm-split": (
        lambda multi_day_mm, assigned_day_one_mm, day_two_mm: (abs(multi_day_mm - assigned_day_one_mm - day_two_mm))),
    "check-area-weighted-basin-depth": (
        lambda north_mm, south_mm, north_percent, reported_tenths_mm: (abs((north_mm * north_percent + south_mm * (100 - north_percent) + 5) // 10 - reported_tenths_mm))
        if north_percent <= 100 else None),
    "find-nested-duration-rainfall-inversions": (
        lambda hour_max_mm, day_max_mm: (max(0, hour_max_mm - day_max_mm))),
    "audit-monthly-anomaly-sign": (
        lambda observed_mm, normal_mm, published_surplus_mm: (abs(max(0, observed_mm - normal_mm) - published_surplus_mm))),
    "estimate-wet-day-threshold-sensitivity": (
        lambda wet_low, borderline, wet_high: (abs(wet_low - borderline - wet_high))
        if borderline <= wet_low else None),
    "audit-rain-event-segmentation": (
        lambda wet_blocks, dry_gaps_over_limit, reported_events: (abs(dry_gaps_over_limit + 1 - reported_events))
        if wet_blocks > dry_gaps_over_limit else None),
    "check-podcast-crossfade-duration": (
        lambda raw_ms, joins, overlap_ms, bounced_ms: (abs(raw_ms - joins * overlap_ms - bounced_ms))
        if joins * overlap_ms < raw_ms else None),
    "reconcile-pcm-file-payload-length": (
        lambda frames, channels, bytes_per_sample, payload_bytes: (abs(frames * channels * bytes_per_sample - payload_bytes))
        if frames * channels * bytes_per_sample > 0 else None),
    "plan-audio-loop-bar-alignment": (
        lambda bars, beats_per_bar, bpm, rendered_ms: (abs(bars * beats_per_bar * 60000 // bpm - rendered_ms))
        if bars * beats_per_bar * bpm > 0 else None),
    "detect-a-mono-fold-peak-risk": (
        lambda left_peak, right_peak, ceiling: (max(0, left_peak + right_peak - ceiling))
        if ceiling > 0 else None),
    "identify-clipped-preroll-on-an-edit": (
        lambda clip_start, source_start, requested_handle: (max(0, requested_handle - (clip_start - source_start)))
        if clip_start >= source_start else None),
    "audit-a-resampled-audio-master": (
        lambda source_hz, target_hz, source_frames, target_frames: (abs((source_frames * target_hz + source_hz // 2) // source_hz - target_frames))
        if source_hz * target_hz * source_frames > 0 else None),
    "check-spoken-word-pickup-spacing": (
        lambda previous_end_ms, pickup_start_ms, minimum_gap_ms: (max(0, minimum_gap_ms + previous_end_ms - pickup_start_ms))
        if pickup_start_ms >= previous_end_ms else None),
    "rebuild-chapter-marker-positions-after-cuts": (
        lambda original_ms, removed_before_ms, inserted_before_ms, new_marker_ms: (abs(original_ms - removed_before_ms + inserted_before_ms - new_marker_ms))
        if original_ms >= removed_before_ms else None),
    "assess-silent-padding-in-a-voice-export": (
        lambda leading_ms, trailing_ms, maximum_each_ms: (max(0, leading_ms - maximum_each_ms) + max(0, trailing_ms - maximum_each_ms))),
    "estimate-uncompressed-recording-capacity": (
        lambda free_bytes, sample_hz, bytes_per_frame, needed_seconds: (max(0, needed_seconds - free_bytes // (sample_hz * bytes_per_frame)))
        if sample_hz * bytes_per_frame > 0 else None),
    "protect-a-subject-during-centre-crop": (
        lambda canvas_width, crop_width, subject_left, subject_right: (subject_right - subject_left - max(0, min(subject_right, (canvas_width - crop_width) // 2 + crop_width) - max(subject_left, (canvas_width - crop_width) // 2)))
        if canvas_width >= crop_width > 0 and subject_left < subject_right <= canvas_width else None),
    "check-square-pixel-display-aspect": (
        lambda width, height, aspect_x, aspect_y: (abs(height - (width * aspect_y + aspect_x // 2) // aspect_x))
        if width * height * aspect_x * aspect_y > 0 else None),
    "calculate-contact-sheet-overflow": (
        lambda thumbs, columns, thumb_height, gutter, printable_height: (max(0, (thumbs + columns - 1) // columns * (thumb_height + gutter) - gutter - printable_height))
        if thumbs * columns * thumb_height > 0 else None),
    "verify-alpha-channel-retention": (
        lambda transparent_pixels, translucent_pixels, nonopaque_export: (abs(transparent_pixels + translucent_pixels - nonopaque_export))),
    "compute-panorama-seam-coverage": (
        lambda frames, frame_width, overlap, output_width: (max(0, output_width - (frames * frame_width - (frames - 1) * overlap)))
        if frames > 0 and frame_width > overlap else None),
    "check-print-bleed-on-both-edges": (
        lambda page_width, artwork_width, required_each: (max(0, page_width + 2 * required_each - artwork_width))
        if artwork_width >= page_width else None),
    "flag-excessive-palette-reduction": (
        lambda required_swatches, reserved_slots, palette_bits: (max(0, required_swatches + reserved_slots - 2 ** palette_bits))
        if 1 <= palette_bits <= 16 else None),
    "audit-sprite-atlas-packing": (
        lambda sheet_width, sheet_height, tile_width, tile_height, requested: (max(0, requested - sheet_width // tile_width * (sheet_height // tile_height)))
        if tile_width * tile_height > 0 else None),
    "size-an-image-pyramid-level": (
        lambda full_width, downsample_factor, tile_width, recorded_columns: (abs((full_width + downsample_factor * tile_width - 1) // (downsample_factor * tile_width) - recorded_columns))
        if full_width * downsample_factor * tile_width > 0 else None),
    "estimate-decoded-image-memory": (
        lambda width, height, bytes_per_pixel, budget_bytes: (max(0, width * height * bytes_per_pixel - budget_bytes))
        if width * height * bytes_per_pixel > 0 else None),
    "reconstruct-midnight-work-intervals": (
        lambda start_minute, finish_minute, recorded_minutes: (abs(1440 - start_minute + finish_minute - recorded_minutes))
        if finish_minute < start_minute < 1440 else None),
    "detect-time-rounding-accumulation": (
        lambda sessions, exact_minutes_each, quantum_minutes, reported_total: (abs(sessions * ((exact_minutes_each + quantum_minutes - 1) // quantum_minutes) * quantum_minutes - reported_total))
        if quantum_minutes > 0 and sessions * exact_minutes_each > 0 else None),
    "isolate-overlapping-activity-timers": (
        lambda start_a, end_a, start_b, end_b: (max(0, min(end_a, end_b) - max(start_a, start_b)))
        if start_a < end_a and start_b < end_b else None),
    "measure-unclassified-effort-after-tagging": (
        lambda total, client_tag, internal_tag, dual_tag: (total - client_tag - internal_tag + dual_tag)
        if dual_tag <= min(client_tag, internal_tag) and client_tag + internal_tag - dual_tag <= total else None),
    "verify-split-shift-break-deductions": (
        lambda elapsed, gap, other_breaks, claimed_active: (abs(elapsed - gap - other_breaks - claimed_active))
        if elapsed >= gap + other_breaks else None),
    "compare-logged-effort-with-the-project-time-cap": (
        lambda approved_hours, posted_minutes, pending_minutes: (max(0, posted_minutes + pending_minutes - 60 * approved_hours))),
    "audit-time-export-decimal-conversion": (
        lambda whole_hours, minute_part, reported_hundredths: (abs(whole_hours * 100 + (100 * minute_part + 30) // 60 - reported_hundredths))
        if minute_part < 60 else None),
    "check-work-log-submission-cadence": (
        lambda period_close_day, allowed_days, submission_day: (max(0, submission_day - period_close_day - allowed_days))
        if submission_day >= period_close_day else None),
    "reconcile-inherited-time-across-transfers": (
        lambda original_minutes, retained_minutes, target_one, target_two: (abs(original_minutes - retained_minutes - target_one - target_two))
        if retained_minutes <= original_minutes else None),
    "check-timesheet-daylight-transition": (
        lambda wall_minutes, forward_jump_minutes, reported_elapsed: (abs(wall_minutes - forward_jump_minutes - reported_elapsed))
        if 0 < forward_jump_minutes < wall_minutes else None),
    "size-a-multi-order-picking-cart": (
        lambda orders, totes_each, tote_positions, trips_planned: (max(0, (orders * totes_each + tote_positions - 1) // tote_positions - trips_planned))
        if totes_each * tote_positions > 0 else None),
    "prioritize-pick-face-refills": (
        lambda wave_need, pick_face, reserve_stock, planned_refill: (max(0, min(reserve_stock, wave_need - pick_face) - planned_refill))),
    "check-pallet-layer-integrity": (
        lambda case_count, cases_per_layer: (case_count % cases_per_layer)
        if cases_per_layer > 0 else None),
    "compare-mirrored-aisle-travel": (
        lambda aisle_length_m, deepest_pick_m: (max(0, aisle_length_m - 2 * deepest_pick_m))
        if deepest_pick_m <= aisle_length_m else None),
    "detect-lot-rotation-exceptions": (
        lambda older_available, total_picked, older_picked: (min(older_available, total_picked) - older_picked)
        if older_picked <= min(older_available, total_picked) else None),
    "reconcile-pick-substitutions-with-order-lines": (
        lambda original_lines, exact_lines, substitutes, omitted_lines: (abs(original_lines - exact_lines - substitutes - omitted_lines))
        if original_lines >= exact_lines + substitutes else None),
    "check-dock-wave-staging-positions": (
        lambda early_pallets, loaded_before_next, next_pallets, positions: (max(0, early_pallets - loaded_before_next + next_pallets - positions))
        if early_pallets >= loaded_before_next else None),
    "test-consolidation-tote-identity-coverage": (
        lambda totes, labels_scanned, repeat_scans: (abs(totes - (labels_scanned - repeat_scans)))
        if labels_scanned >= repeat_scans else None),
    "check-pick-wave-cutoff-feasibility": (
        lambda lines, lines_per_min, pack_min, remaining_min: (max(0, (lines + lines_per_min - 1) // lines_per_min + pack_min - remaining_min))
        if lines_per_min > 0 else None),
    "audit-broken-case-returns-to-shelf": (
        lambda cases_opened, units_per_case, loose_picks, returned_to_bin: (abs(cases_opened * units_per_case - loose_picks - returned_to_bin))
        if cases_opened * units_per_case >= loose_picks else None),
    "verify-course-category-weights": (
        lambda projects_percent, exams_percent, practice_percent: (abs(100 - projects_percent - exams_percent - practice_percent))
        if max(projects_percent, exams_percent, practice_percent) <= 100 else None),
    "check-attainable-assessment-maximum": (
        lambda items, points_each, bonus_pool, stated_max: (abs(items * points_each + bonus_pool - stated_max))
        if items * points_each > 0 else None),
    "plan-question-bank-variant-capacity": (
        lambda pool_items, items_per_form, distinct_forms: (max(0, items_per_form * distinct_forms - pool_items))
        if items_per_form * distinct_forms > 0 else None),
    "check-module-unlock-chronology": (
        lambda prerequisite_end_day, review_days, next_unlock_day: (max(0, prerequisite_end_day + review_days - next_unlock_day))),
    "budget-anonymous-peer-review-rounds": (
        lambda submissions, reviews_each, reviewers, reviews_per_reviewer: (max(0, submissions * reviews_each - reviewers * reviews_per_reviewer))
        if reviews_each <= reviewers and submissions * reviews_each > 0 else None),
    "audit-course-video-study-load": (
        lambda video_minutes, playback_percent, exercises_min, budget_min: (max(0, (video_minutes * 100 + playback_percent - 1) // playback_percent + exercises_min - budget_min))
        if playback_percent > 0 else None),
    "confirm-rubric-scale-continuity": (
        lambda lower_band_max, upper_band_min: (abs(upper_band_min - lower_band_max - 1))
        if lower_band_max <= 100 and upper_band_min <= 100 else None),
    "test-assignment-retry-window": (
        lambda attempts, attempt_minutes, cooldown_minutes, window_minutes: (max(0, attempts * attempt_minutes + (attempts - 1) * cooldown_minutes - window_minutes))
        if attempts * attempt_minutes > 0 else None),
    "check-course-exclusion-rule-feasibility": (
        lambda tasks, exempt_tasks, exclusion_count, retained_min: (max(0, exclusion_count + retained_min - (tasks - exempt_tasks)))
        if tasks >= exempt_tasks + exclusion_count else None),
    "balance-course-outcome-assessment-coverage": (
        lambda outcomes, distinct_mapped, waived: (outcomes - distinct_mapped - waived)
        if outcomes >= distinct_mapped + waived else None),
    "calculate-recipe-batch-scaling-residue": (
        lambda base_servings, ingredient_g, target_servings, planned_g: (max(0, (ingredient_g * target_servings + base_servings - 1) // base_servings - planned_g))
        if base_servings * ingredient_g * target_servings > 0 else None),
    "reconcile-trimmed-produce-yield": (
        lambda raw_g, trim_g, expected_yield_percent: (max(0, (raw_g * expected_yield_percent + 99) // 100 - (raw_g - trim_g)))
        if raw_g >= trim_g and expected_yield_percent <= 100 else None),
    "plan-serving-utensil-portions": (
        lambda pot_ml, ladle_ml, ladles_per_serving, requested: (max(0, requested - pot_ml // (ladle_ml * ladles_per_serving)))
        if ladle_ml * ladles_per_serving > 0 else None),
    "reconcile-menu-ingredient-commitments": (
        lambda available_g, soup_g, salad_g, garnish_g: (max(0, soup_g + salad_g + garnish_g - available_g))),
    "measure-buffet-pan-turnover": (
        lambda portions, portions_per_pan, initial_pans, scheduled_swaps: (max(0, (portions + portions_per_pan - 1) // portions_per_pan - initial_pans - scheduled_swaps))
        if portions_per_pan > 0 else None),
    "check-waste-log-container-tare": (
        lambda gross_g, bins, empty_bin_g, declared_net_g: (abs(gross_g - bins * empty_bin_g - declared_net_g))
        if gross_g >= bins * empty_bin_g else None),
    "compare-plate-waste-per-cover": (
        lambda plate_waste_g, covers, benchmark_g: (max(0, plate_waste_g - covers * benchmark_g))
        if covers > 0 else None),
    "audit-donation-packing-leftovers": (
        lambda available_g, pack_g, permitted_remainder_g: (max(0, available_g % pack_g - permitted_remainder_g))
        if pack_g > 0 else None),
    "check-pantry-shopping-list-units": (
        lambda required_g, pantry_g, pack_g, planned_packs: (max(0, required_g - pantry_g - pack_g * planned_packs))
        if pack_g > 0 else None),
    "check-meal-forecast-attendance-bias": (
        lambda forecast_covers, actual_covers, tolerance_percent: (max(0, forecast_covers - actual_covers - forecast_covers * tolerance_percent // 100))
        if forecast_covers > 0 and tolerance_percent <= 100 else None),
}


def evaluate(slug, row):
    hold = {"status": "hold"}
    if not isinstance(slug, str) or slug not in RULES or type(row) is not dict or row.get("fictional") is not True:
        return hold
    rule = RULES[slug]
    values = {k: v for k, v in row.items() if k != "fictional"}
    if values.keys() != inspect.signature(rule).parameters.keys():
        return hold
    if any(type(n) is not int or not 0 <= n <= 10**9 for n in values.values()):
        return hold
    variance = rule(**values)
    if type(variance) is not int or variance < 0:
        return hold
    return {"status": "review" if variance else "match", "variance": variance}


def unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate JSON field")
    return data


def main():
    root = Path(__file__).parent
    inputs, keys = [json.loads((root / f).read_bytes(), object_pairs_hook=unique)
                    for f in ("atlas/inputs.json", "answers/atlas.json")]
    if set(inputs) != set(RULES) or set(keys) != set(RULES):
        raise SystemExit("Unexpected roster")
    states = {"case": "review", "control": "match", "hold": "hold"}
    for slug, cases in inputs.items():
        if set(cases) != set(states) or set(keys[slug]) != set(states):
            raise SystemExit("Unexpected fixture set")
        for label, record in cases.items():
            actual = evaluate(slug, record)
            if actual["status"] != states[label] or json.dumps(actual, sort_keys=True) != json.dumps(keys[slug][label], sort_keys=True):
                raise SystemExit(f"Mismatch {slug}/{label}")
    print(f"Verified {len(inputs)} checks and {len(inputs)*len(states)} synthetic results.")


if __name__ == "__main__":
    main()
