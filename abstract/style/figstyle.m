function S = figstyle()
%FIGSTYLE Shared figure style for the abstract (MATLAB twin of figstyle.py, same values).
%   S = figstyle();                 % struct with colours and sizes
%   f = figure('Units','inches','Position',[1 1 S.W_FULL S.H_STD],'Color','w');
%   ax = axes(f); S.applyAxes(ax);  plot(ax, x, y, 'Color', S.C(1,:), 'LineWidth', S.LW);
%   exportgraphics(f, 'name.png', 'Resolution', 300);  % and exportgraphics(f,'name.pdf','ContentType','vector')
% Rules: categorical colours in fixed order S.C(1,:), S.C(2,:) ...; one y-axis per chart (no yyaxis);
% recessive grid; legend for >= 2 series; limit lines dashed in S.INK2; status colours only for pass / fail.
hex = @(h) sscanf(h(2:end), '%2x%2x%2x', [1 3]) / 255;
S.C = [hex('#2a78d6'); hex('#eb6834'); hex('#1baf7a'); hex('#eda100'); ...
       hex('#e87ba4'); hex('#008300'); hex('#6250d6'); hex('#e34948')];
S.INK = hex('#0b0b0b');
S.INK2 = hex('#52514e');
S.GRID = hex('#e4e3df');
S.GOOD = hex('#0a7d32'); S.WARN = hex('#b86e00'); S.BAD = hex('#c62828');
S.W_FULL = 6.3; S.W_HALF = 3.1; S.H_STD = 2.6; S.LW = 1.6;
S.FONT = 'Arial'; S.FS = 8.5;
S.applyAxes = @(ax) set(ax, 'FontName', 'Arial', 'FontSize', 8.5, 'Box', 'off', ...
    'XGrid', 'on', 'YGrid', 'on', 'GridColor', S.GRID, 'GridAlpha', 1, 'LineWidth', 0.6, ...
    'XColor', S.INK2, 'YColor', S.INK2, 'ColorOrder', S.C, 'TickDir', 'out', 'Layer', 'bottom');
end
