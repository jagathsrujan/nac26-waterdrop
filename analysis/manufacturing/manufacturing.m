%% MANUFACTURING  Laser use and time, 3-D print time and filament, part counts, build hours and schedule, cost.
% Run in MATLAB (run_matlab_file). Input: kit_data.json (python analysis/manufacturing/parse_kit.py, parsed from the
% generated DXF / STL / build-kit files and abstract/research/components_robu.csv). Writes results.json.
% Every rate below that is not from a source is an estimate (est.) and is listed in README.md.

here = fileparts(mfilename('fullpath'));
K = jsondecode(fileread(fullfile(here, 'kit_data.json')));
R = struct();

%% ---------------- laser ----------------
sh = K.sheets; mats = unique({sh.material}, 'stable');
spd.cut = struct('balsa_medium', [40 20 8], 'birch_ply', [15 8 4]);   % mm/s fast / nominal / slow (est.; 6.7-127 mm/s reported for 1/16 in balsa)
spd.eng = [150 80 40];        % mm/s engrave score (est.)
spd.pierce = [0.2 0.3 0.5];   % s per closed loop / stroke start (est.)
spd.handle = [1.5 2 3];       % min per sheet: load, focus, frame, unload (est.)
tot_t = zeros(1, 3);
for i = 1:numel(mats)
    k = strcmp({sh.material}, mats{i}); s = sh(k);
    sa = sum(arrayfun(@(q) prod(q.sheet), s)); pa = sum([s.part_area_mm2]);
    key = strrep(mats{i}, ' ', '_'); vc = spd.cut.(key);
    cut = sum([s.cut_mm]); eng = sum([s.engrave_mm]); nl = sum([s.cut_loops]) + sum([s.engrave_strokes]);
    t = cut ./ vc + eng ./ spd.eng + nl .* spd.pierce + numel(s) * 60 * spd.handle;    % s
    tot_t = tot_t + t;
    R.laser.materials(i) = struct('material', mats{i}, 'thickness_mm', s(1).t, 'sheets', numel(s), 'sheet_size_mm', s(1).sheet', ...
        'parts', sum([s.parts]), 'sheet_area_m2', round(sa/1e6, 3), 'part_area_m2', round(pa/1e6, 3), ...
        'utilisation_pct', round(100*pa/sa, 1), 'cut_m', round(cut/1000, 1), 'engrave_m', round(eng/1000, 1), ...
        'cut_loops', sum([s.cut_loops]), 'engrave_strokes', sum([s.engrave_strokes]), 'cut_speed_mm_s_est', vc, ...
        'time_min_fast_nom_slow', round(t/60, 0));
end
R.laser.total = struct('sheets', numel(sh), 'parts', sum([sh.parts]), 'cut_m', round(sum([sh.cut_mm])/1000, 1), ...
    'engrave_m', round(sum([sh.engrave_mm])/1000, 1), 'time_h_fast_nom_slow', round(tot_t/3600, 2), ...
    'inner_loops', sum([sh.inner_loops]), 'rect_slots', sum([sh.rect_slots]));
R.laser.rates_est = spd;

%% ---------------- 3-D printing ----------------
pr = K.prints;
rho = struct('PLA', 1.24, 'PETG', 1.27);          % g/cm3 (typical filament datasheets; est.)
wall = struct('PLA', 1.26, 'PETG', 1.68);         % mm: 3 / 4 perimeters x 0.42 (PRINT_LIST: jigs 3 walls, aircraft 3-4)
infill = struct('PLA', 0.25, 'PETG', 0.30);       % PRINT_LIST: jigs 20-30 %; PETG parts (est.)
rate = struct('PLA', 30, 'PETG', 18);             % g/h on a Bambu P1S, standard 0.2 mm profile (est.)
bed = 256^2 * 0.55;                                % usable bed area per plate, 55 % packing (est.)
grp = {pr.group}'; ug = unique(grp, 'stable');
for i = 1:numel(pr)
    mt = pr(i).material; V = pr(i).vol_mm3; A = pr(i).area_mm2;
    vs = min(V, A * wall.(mt)); m1 = rho.(mt) * (vs + infill.(mt) * max(V - vs, 0)) / 1000;
    pr(i).mass_each = m1; pr(i).mass = m1 * pr(i).qty; pr(i).foot = pr(i).box_mm(1) * pr(i).box_mm(2) * pr(i).qty;
end
for i = 1:numel(ug)
    k = strcmp(grp, ug{i}); p = pr(k); mt = p(1).material;
    plates = ceil(sum([p.foot]) / bed);
    h = sum([p.mass]) / rate.(mt) + 0.1 * plates;
    R.prints.groups(i) = struct('group', ug{i}, 'material', mt, 'files', numel(p), 'pieces', sum([p.qty]), ...
        'filament_g', round(sum([p.mass]), 0), 'plates', plates, 'print_h', round(h, 1));
end
R.prints.total = struct('filament_PLA_g', round(sum([pr(strcmp({pr.material}, 'PLA')).mass]), 0), ...
    'filament_PETG_g', round(sum([pr(strcmp({pr.material}, 'PETG')).mass]), 0), 'print_h', round(sum([R.prints.groups.print_h]), 1), ...
    'pieces', sum([pr.qty]), 'files', numel(pr));
for i = 1:numel(pr)
    R.prints.files(i) = struct('file', pr(i).file, 'material', pr(i).material, 'qty', pr(i).qty, ...
        'mass_each_g', round(pr(i).mass_each, 1), 'box_mm', round(pr(i).box_mm', 1));
end
R.prints.rates_est = struct('rho', rho, 'wall_mm', wall, 'infill', infill, 'rate_g_per_h', rate, 'plate_overhead_h', 0.1);

%% ---------------- part counts ----------------
bd = K.bodies;
R.parts.bodies = bd;
ms = K.materials; strip_rows = ms(strcmp({ms.kind}, 'stock'));
R.parts.summary = struct('laser_parts', sum([sh.parts]), 'laser_balsa', R.laser.materials(1).parts, ...
    'laser_birch', R.laser.materials(2).parts, 'strip_pieces', sum(cellfun(@(c) str2double(c), {strip_rows.count})), ...
    'print_pieces_aircraft', sum([pr(~strcmp({pr.material}, 'PLA') & ~[pr.ground_only]).qty]), ...
    'print_pieces_jigs', sum([pr(strcmp({pr.material}, 'PLA')).qty]), ...
    'model_bodies_flight', sum([bd(~strcmp({bd.assembly}, 'Jigs')).bodies]));

%% ---------------- build hours and schedule ----------------
% tasks: name, labour h (from the build-guide steps x minutes per step, est.), max crew, cure (next day), predecessors
g = K.guide; st = [g.steps]; ttl = {g.title};
mps = 6;   % minutes per build-guide step (est.)
hsec = @(ix, f) sum(st(ix)) * mps / 60 * f;
day_h = 4;   % working hours per person per day (students in term, est.)
ph = R.prints.total.print_h; lh = R.laser.total.time_h_fast_nom_slow(2);
mc = 0.25;   % a machine / shop task holds a quarter of one person (loading, checks)
T = {
 'Buy material, slice prints',         3,                          2, false, {}
 'Print jigs and PETG parts (printer)', mc * (ph / 24 * day_h),    mc, false, {'Buy material, slice prints'}
 'Laser cutting (shop)',               mc * (4 + lh),              mc, false, {'Buy material, slice prints'}
 'Lamination (sides, thick parts)',    hsec(1:3, 1.5),             2, true,  {'Laser cutting (shop)'}
 'Pod on the jig base',                hsec(4:11, 1.3),            2, true,  {'Lamination (sides, thick parts)', 'Print jigs and PETG parts (printer)'}
 'Wing on the cradles',                hsec(13:18, 1.3),           2, true,  {'Laser cutting (shop)', 'Print jigs and PETG parts (printer)'}
 'Ailerons',                           hsec(19, 1.0),              1, true,  {'Wing on the cradles'}
 'Tail surfaces',                      hsec(20, 1.2),              1, true,  {'Lamination (sides, thick parts)', 'Print jigs and PETG parts (printer)'}
 'Reservoir and release unit',         hsec(12, 1.2) + 4,          1, false, {'Pod on the jig base'}
 'Covering, skids, hinges',            hsec(21:22, 3.0),           2, false, {'Pod on the jig base', 'Ailerons', 'Tail surfaces'}
 'Linkages',                           hsec(23, 1.3),              2, false, {'Covering, skids, hinges'}
 'Electronics, CG',                    hsec(24, 2.0),              2, false, {'Linkages', 'Reservoir and release unit'}
 'Checks (leak, drop, drain, release)', 6,                         2, true,  {'Electronics, CG'} };
nt = size(T, 1); work = cell2mat(T(:,2)); crew = cell2mat(T(:,3)); cure = cell2mat(T(:,4));
pred = cellfun(@(c) find(ismember(T(:,1), c)), T(:,5), 'UniformOutput', false);
R.build.task_names = T(:,1)'; R.build.labour_h = round(work', 1); R.build.crew = crew';
hum = crew >= 1; R.build.total_labour_h = round(sum(work(hum)), 0);
R.build.labour_h_at_9min_per_step = round(sum(work(hum)) * 1.5, 0); R.build.machine_tasks = T(~hum, 1)';
R.build.minutes_per_step_est = mps; R.build.day_h_est = day_h;
teams = [2 3 4];
for n = teams
    [s0, e0] = schedule(work, crew, cure, pred, n, day_h);
    R.build.(sprintf('team%d', n)) = struct('start_day', round(s0, 2)', 'end_day', round(e0, 2)', 'calendar_days', ceil(max(e0)));
end

%% ---------------- cost ----------------
P = K.prices; cost = struct('category', {}, 'item', {}, 'qty', {}, 'unit_inr', {}, 'line_inr', {}, 'source', {});
if ~isempty(P)
    for i = 1:numel(P)
        q = P(i).qty; if q <= 0, continue; end
        u = P(i).price; src = 'components_robu.csv';
        if isempty(u) || (isnumeric(u) && isnan(u)), u = 100; src = 'placeholder (price not captured)'; end
        if P(i).price_est, src = [src ' (est.)']; end
        if strcmp(P(i).item, 'balsa 1.5 mm'), q = 25; src = [src '; qty from build-kit/MATERIALS.md (25 sheets)']; end
        cost(end+1) = struct('category', P(i).category, 'item', P(i).item, 'qty', q, 'unit_inr', u, 'line_inr', u*q, 'source', src); %#ok<SAGROW>
    end
end
extra = {
 'materials', 'PLA filament for the jigs (1 kg spools)', ceil(R.prints.total.filament_PLA_g / 1000), 869, 'placeholder: priced as the PETG spool (est.)'
 'materials', 'PVA wood glue (Fevicol SH, 500 g)', 1, 150, 'placeholder (est.)'
 'materials', 'hook-and-loop strap 20 mm, 1 m', 1, 100, 'placeholder (est.)'
 'materials', 'spring-steel wire 1.2 / 1.5 mm, carbon rod 2 / 4 mm', 1, 300, 'placeholder (est.)'
 'services',  'laser cutting (shop), nominal time', ceil(R.laser.total.time_h_fast_nom_slow(2)*60), 15, 'placeholder: INR 15 per laser minute (est.)'
 'spares',    'spare MG90S servos', 2, 126, 'components_robu.csv unit price'
 'spares',    'spare propellers (GemFan 10x5)', 2, 140, 'components_robu.csv unit price'
 'spares',    'spare balsa / ply for repairs', 1, 1000, 'placeholder (est.)' };
for i = 1:size(extra, 1)
    cost(end+1) = struct('category', extra{i,1}, 'item', extra{i,2}, 'qty', extra{i,3}, 'unit_inr', extra{i,4}, ...
        'line_inr', extra{i,3}*extra{i,4}, 'source', extra{i,5}); %#ok<SAGROW>
end
cats = unique({cost.category}, 'stable');
for i = 1:numel(cats)
    k = strcmp({cost.category}, cats{i});
    R.cost.by_category(i) = struct('category', cats{i}, 'inr', sum([cost(k).line_inr]));
end
sub = sum([cost.line_inr]);
R.cost.lines = cost; R.cost.subtotal_inr = sub; R.cost.contingency_pct = 15;
R.cost.contingency_inr = round(0.15 * sub, -1); R.cost.total_inr = round(1.15 * sub, -1);
k = ismember({cost.category}, {'ground', 'tools'});
R.cost.aircraft_only_inr = round(sum([cost(~k).line_inr]) * 1.15, -1);

fid = fopen(fullfile(here, 'results.json'), 'w'); fwrite(fid, jsonencode(R, 'PrettyPrint', true)); fclose(fid);
fprintf('laser: %d sheets, cut %.1f m, engrave %.1f m, time %.1f / %.1f / %.1f h; util %.1f / %.1f %%\n', R.laser.total.sheets, ...
    R.laser.total.cut_m, R.laser.total.engrave_m, R.laser.total.time_h_fast_nom_slow, R.laser.materials(1).utilisation_pct, R.laser.materials(2).utilisation_pct);
fprintf('prints: PLA %d g, PETG %d g, %.1f h, %d pieces\n', R.prints.total.filament_PLA_g, R.prints.total.filament_PETG_g, R.prints.total.print_h, R.prints.total.pieces);
fprintf('labour %.0f h; calendar days team 2/3/4: %d / %d / %d\n', R.build.total_labour_h, R.build.team2.calendar_days, R.build.team3.calendar_days, R.build.team4.calendar_days);
fprintf('cost: subtotal %.0f, total %.0f INR (aircraft only %.0f)\n', sub, R.cost.total_inr, R.cost.aircraft_only_inr);

function [s0, e0] = schedule(work, crew, cure, pred, n, day_h)
% list scheduling in working hours: free people join ready tasks (longest remaining chain first), up to the task's
% crew; a task that needs a cure lets its successors start at the next day.
nt = numel(work); rem = work; s0 = nan(nt, 1); e0 = nan(nt, 1); ready_at = zeros(nt, 1);
dt = 0.25; t = 0;
% priority = longest path to the end (labour)
succ = cell(nt, 1); for i = 1:nt, for j = pred{i}', succ{j}(end+1) = i; end, end
pri = work; for it = 1:nt, for i = 1:nt, if ~isempty(succ{i}), pri(i) = work(i) + max(pri(succ{i})); end, end, end
while any(rem > 1e-9) && t < 5000
    ok = false(nt, 1);
    for i = 1:nt
        ok(i) = rem(i) > 1e-9 && all(rem(pred{i}) <= 1e-9) && all(ready_at(pred{i}) <= t + 1e-9);
    end
    idx = find(ok); [~, o] = sort(pri(idx), 'descend'); idx = idx(o);
    free = n;
    for i = idx'
        a = min(crew(i), free); if a <= 0, break; end
        if isnan(s0(i)), s0(i) = t; end
        rem(i) = rem(i) - a * dt; free = free - a;
        if rem(i) <= 1e-9
            e0(i) = t + dt;
            if cure(i), ready_at(i) = ceil((t + dt) / day_h + 1e-9) * day_h; else, ready_at(i) = t + dt; end
        end
    end
    t = t + dt;
end
s0 = s0 / day_h; e0 = max(e0, ready_at) / day_h;
end
