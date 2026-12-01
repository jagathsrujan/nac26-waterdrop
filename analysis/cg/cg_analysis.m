%% CG_ANALYSIS  CG table by group, allowed CG range, battery trim sensitivity, CG check points (rev B).
% Run in MATLAB (run_matlab_file). Inputs (generated, never typed): mass_items.json (python analysis/cg/export_masses.py,
% the p2_cg method behind KEY_NUMBERS), ../../aircraft/key_numbers.json, ../release/results.json (CG during the drain).
% Writes results.json and fig/cg_battery_trim.(png|pdf). Frame: X aft from the wing LE, Z up, mm.

here = fileparts(mfilename('fullpath'));
repo = fullfile(here, '..', '..');
addpath(fullfile(repo, 'abstract', 'style'));
S = figstyle();
MI = jsondecode(fileread(fullfile(here, 'mass_items.json')));
KN = jsondecode(fileread(fullfile(repo, 'aircraft', 'key_numbers.json')));
RR = jsondecode(fileread(fullfile(repo, 'analysis', 'release', 'results.json')));
figdir = fullfile(here, 'fig'); if ~exist(figdir, 'dir'), mkdir(figdir); end
R = struct();

it = MI.items; m = [it.m]'; x = [it.x]'; z = [it.z]'; grp = {it.group}'; nm = {it.name}';
M0 = sum(m); X0 = sum(m .* x) / M0; Z0 = sum(m .* z) / M0;
R.empty = struct('mass_g', round(M0, 1), 'x_cg', round(X0, 2), 'z_cg', round(Z0, 2), ...
    'key_numbers_mass_g', KN.mass.empty_g, 'key_numbers_x_cg', KN.mass.cg_empty_x_mm);

% ---- table by group (assemblies of the model) ----
G = unique(grp, 'stable');
for i = 1:numel(G)
    k = strcmp(grp, G{i});
    mg = sum(m(k)); xg = sum(m(k) .* x(k)) / mg; zg = sum(m(k) .* z(k)) / mg;
    R.groups(i) = struct('group', G{i}, 'mass_g', round(mg, 1), 'x', round(xg, 1), 'z', round(zg, 1), ...
        'moment_gmm', round(mg * xg, 0), 'share_pct', round(100 * mg / M0, 1));
end
% water (full bottle): KEY_NUMBERS X 80 and the geometry centroid of the release analysis
mw = KN.mass.water_g; xw80 = KN.mass.water_centroid_x_mm; xwg = RR.cg_release.x_full_water_centroid; zwg = RR.cg_release.z_full_water_centroid;
XL = (M0 * X0 + mw * xw80) / (M0 + mw); XLg = (M0 * X0 + mw * xwg) / (M0 + mw); ZL = (M0 * Z0 + mw * zwg) / (M0 + mw);
R.loaded = struct('mass_g', round(M0 + mw, 1), 'x_cg_water_at_80', round(XL, 2), 'x_cg_water_geometry', round(XLg, 2), ...
    'z_cg', round(ZL, 2), 'water_x_geometry', xwg);

% ---- main items for the diagram ----
pick = { 'Battery', {'BATTERY'}; 'Motor + collet + prop', {'MOTOR','COLLET','PROP-DISC'}; 'ESC', {'ESC'}; ...
         'Receiver', {'RECEIVER'}; 'Release servo', {'RELEASE-SERVO'}; 'Tail servos', {'TSERVO-R','TSERVO-L'}; ...
         'Wing servos', {'SERVO-W-R','SERVO-W-L'}};
for i = 1:size(pick, 1)
    k = ismember(nm, pick{i,2});
    R.items(i) = struct('item', pick{i,1}, 'mass_g', round(sum(m(k)), 1), 'x', round(sum(m(k).*x(k))/sum(m(k)), 1), ...
        'z', round(sum(m(k).*z(k))/sum(m(k)), 1));
end
el = ismember(nm, [pick{:,2}]);
for gname = {'Pod', 'Wing', 'Tail', 'Reservoir'}
    k = strcmp(grp, gname{1}) & ~el;
    if gname{1} == "Wing", k = k | ismember(grp, {'Aileron-R', 'Aileron-L'}); end
    if gname{1} == "Tail", k = k | ismember(grp, {'Elevator', 'Rudder'}); end
    R.items(end+1) = struct('item', [gname{1} ' structure'], 'mass_g', round(sum(m(k)), 1), ...
        'x', round(sum(m(k).*x(k))/sum(m(k)), 1), 'z', round(sum(m(k).*z(k))/sum(m(k)), 1));
end
R.items(end+1) = struct('item', 'Water (1000 mL)', 'mass_g', mw, 'x', round(xwg, 1), 'z', round(zwg, 1));

% ---- allowed CG range ----
xnp = KN.aero.neutral_point_x_mm; c = KN.dimensions.chord_mm;
R.range = struct('x_np', xnp, 'mac_mm', c, 'x_fwd_SM15', round(xnp - 0.15*c, 1), 'x_aft_SM5', round(xnp - 0.05*c, 1), ...
    'x_aft_R21_SM7', round(xnp - 0.07*c, 1), 'SM_empty_pct', round((xnp - X0)/c*100, 2), 'SM_loaded_pct', round((xnp - XL)/c*100, 2), ...
    'cg_pct_mac_empty', round(X0/c*100, 1), 'cg_pct_mac_loaded', round(XL/c*100, 1));
R.release = struct('x_cg_start', RR.cg_release.x_cg_start, 'x_cg_end', RR.cg_release.x_cg_end, 'x_cg_min', RR.cg_release.x_cg_min, ...
    'x_cg_max', RR.cg_release.x_cg_max, 'SM_min_pct', RR.cg_release.SM_min_pct, 'SM_eff_min_pct', RR.cg_release.SM_eff_min_pct);

% ---- battery trim sensitivity ----
kb = strcmp(nm, 'BATTERY'); mb = m(kb); xb = x(kb);
rng = MI.battery.slide_range_x_bal_params;      % battery centre range on the tray (bal_params)
R.battery = struct('mass_g', mb, 'x_now', xb, 'range_x', rng', ...
    'dx_cg_per_10mm_empty', round(10 * mb / M0, 3), 'dx_cg_per_10mm_loaded', round(10 * mb / (M0 + mw), 3), ...
    'cg_empty_span', round(([rng(1) rng(2)] - xb) * mb / M0 + X0, 2), ...
    'cg_loaded_span', round(([rng(1) rng(2)] - xb) * mb / (M0 + mw) + XL, 2), ...
    'move_for_x80_empty_mm', round((80 - X0) * M0 / mb, 1), 'move_for_x80_loaded_mm', round((80 - XL) * (M0 + mw) / mb, 1));
kr = strcmp(nm, 'RECEIVER');
R.trim_levers = struct('receiver_per_10mm_empty', round(10 * m(kr) / M0, 3), ...
    'nose_ballast_1g_at_x_minus180_empty', round((-180 - X0) / (M0 + 1), 3), ...
    'tail_1g_at_x690_empty', round((690 - X0) / (M0 + 1), 3));

% ---- pre-flight CG check points ----
R.check = struct('mark_fwd_limit', R.range.x_fwd_SM15, 'mark_target_loaded', round(XL, 1), 'mark_target_empty', round(X0, 1), ...
    'mark_aft_limit', R.range.x_aft_R21_SM7, 'accept_band', [round(XL, 0) - 4, round(XL, 0) + 4], ...
    'note', 'balance under the wing lower surface at Y +-80 mm (outboard of the pod); band = design +-4 mm (SM 11.2-14.1 %)');
R.check.accept_SM_pct = round((xnp - R.check.accept_band) / c * 100, 1);

% ---- figure: CG against the battery position ----
xbs = linspace(rng(1) - 10, rng(2), 50);
f = figure('Units', 'inches', 'Position', [1 1 S.W_HALF*1.6 2.5], 'Color', 'w', 'Visible', 'off');
ax = axes(f); S.applyAxes(ax); hold(ax, 'on');
patch(ax, [xbs(1) xbs(end) xbs(end) xbs(1)], [R.range.x_fwd_SM15 R.range.x_fwd_SM15 R.range.x_aft_R21_SM7 R.range.x_aft_R21_SM7], ...
    S.GRID, 'EdgeColor', 'none', 'HandleVisibility', 'off');
plot(ax, xbs, X0 + (xbs - xb) * mb / M0, 'Color', S.C(1,:), 'LineWidth', S.LW);
plot(ax, xbs, XL + (xbs - xb) * mb / (M0 + mw), 'Color', S.C(2,:), 'LineWidth', S.LW);
yline(ax, R.range.x_fwd_SM15, '--', 'SM 15 %', 'Color', S.INK2, 'LineWidth', 0.9, 'FontSize', 7, 'HandleVisibility', 'off');
yline(ax, R.range.x_aft_R21_SM7, '--', 'R21: SM 7 %', 'Color', S.INK2, 'LineWidth', 0.9, 'FontSize', 7, 'HandleVisibility', 'off');
xline(ax, xb, ':', 'battery as built', 'Color', S.INK2, 'LineWidth', 0.9, 'FontSize', 7, 'HandleVisibility', 'off', 'LabelVerticalAlignment', 'bottom');
xlabel(ax, 'Battery centre X (mm)'); ylabel(ax, 'CG X (mm)');
legend(ax, {'empty', 'loaded (1000 mL)'}, 'Box', 'off', 'FontSize', 7, 'Location', 'northwest');
ylim(ax, [70 100]);
exportgraphics(f, fullfile(figdir, 'cg_battery_trim.png'), 'Resolution', 300);
exportgraphics(f, fullfile(figdir, 'cg_battery_trim.pdf'), 'ContentType', 'vector'); close(f);

fid = fopen(fullfile(here, 'results.json'), 'w'); fwrite(fid, jsonencode(R, 'PrettyPrint', true)); fclose(fid);
fprintf('empty %.1f g X %.2f Z %.2f; loaded X %.2f (geom %.2f); range %.1f-%.1f (R21 %.1f)\n', M0, X0, Z0, XL, XLg, ...
    R.range.x_fwd_SM15, R.range.x_aft_SM5, R.range.x_aft_R21_SM7);
fprintf('battery per 10 mm: empty %.2f, loaded %.2f mm\n', R.battery.dx_cg_per_10mm_empty, R.battery.dx_cg_per_10mm_loaded);
