function S = figstyle()
%FIGSTYLE Shared figure style for the abstract (MATLAB twin of figstyle.py, same values).
%   S = figstyle();                 % struct with colours and sizes
%   f = figure('Units','inches','Position',[1 1 S.W_FULL S.H_STD],'Color','w');
%   ax = axes(f); S.applyAxes(ax);  plot(ax, x, y, 'Color', S.C(1,:), 'LineWidth', S.LW);
%   exportgraphics(f, 'name.png', 'Resolution', 300);  % and exportgraphics(f,'name.pdf','ContentType','vector')
% Palette: UVCE college colours from the emblem (gold, dark gold) with slate blue and greys, as in abstract.css.
% Rules: categorical colours in fixed order S.C(1,:), S.C(2,:) ...; one y-axis per chart (no yyaxis);
% light grid; no chart titles (the caption says it), only short panel labels '(a) ...'; small legends;
% limit lines dashed in S.INK2; status colours only for pass / fail.
hex = @(h) sscanf(h(2:end), '%2x%2x%2x', [1 3]) / 255;
S.C = [hex('#8a5d00'); hex('#2f4a66'); hex('#b0472c'); hex('#5b7f3a'); ...
       hex('#d29f1c'); hex('#8c8c8c'); hex('#6a4c93'); hex('#2b8a8a')];
S.GOLD = hex('#b78414'); S.GOLD_DARK = hex('#724700'); S.TINT = hex('#f6efdc'); S.WATER = hex('#d5e5f2');
S.INK = hex('#1a1a1a');
S.INK2 = hex('#555555');
S.GRID = hex('#ebebeb');
S.GOOD = hex('#3f7a2e'); S.WARN = hex('#b8860b'); S.BAD = hex('#b0302a');
S.W_FULL = 6.3; S.W_HALF = 3.1; S.H_STD = 2.6; S.LW = 1.6;
S.FONT = 'Calibri'; S.FS = 9;
S.applyAxes = @(ax) set(ax, 'FontName', 'Calibri', 'FontSize', 9, 'Box', 'off', ...
    'XGrid', 'on', 'YGrid', 'on', 'GridColor', S.GRID, 'GridAlpha', 1, 'GridLineWidth', 0.4, 'LineWidth', 0.6, ...
    'XColor', S.INK2, 'YColor', S.INK2, 'ColorOrder', S.C, 'TickDir', 'out', 'Layer', 'bottom', ...
    'TitleFontWeight', 'normal', 'TitleFontSizeMultiplier', 1.0, 'TitleHorizontalAlignment', 'left');
end
