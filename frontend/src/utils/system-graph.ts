import type { ModelPoint, VisualComposition } from '@/types/system-risk';
import { NODE_HEIGHT, NODE_WIDTH } from '@/utils/system-modeler';

export type GraphTheme = 'light' | 'dark';
export const GRAPH_THEMES = {
  light: { background:'#f5f7fc', surface:'#ffffff', node:'#ffffff', text:'#17253f', muted:'#52627b', border:'#ccd6e5', grid:'#c8d3e4', focus:'#1f6c2b', shadow:'#93a4bd', button:'#edf1f8', selected:'#e7f2e3', conduit:'#55738c',
    types:{plc:'#4f46e5',sensor:'#047857',drive:'#a16207',actuator:'#c2410c',computer:'#1d4ed8',software:'#7e22ce',network:'#0e7490',safety:'#be185d',external:'#b91c1c',datastore:'#6d28d9',service:'#0369a1',identity:'#0f766e',operator:'#475569',power:'#854d0e',other:'#475569'},
    edges:{data:'#2563eb',control:'#b45309',management:'#9333ea',update:'#047857',dependency:'#64748b'} },
  dark: { background:'#101827', surface:'#182337', node:'#1d2b42', text:'#f1f5ff', muted:'#afbed5', border:'#3b4e6a', grid:'#30405a', focus:'#b8e986', shadow:'#020617', button:'#24344f', selected:'#203b2e', conduit:'#85a7c7',
    types:{plc:'#b5baff',sensor:'#6ee7b7',drive:'#fcd34d',actuator:'#fdba74',computer:'#93c5fd',software:'#d8b4fe',network:'#67e8f9',safety:'#f9a8d4',external:'#fca5a5',datastore:'#c4b5fd',service:'#7dd3fc',identity:'#5eead4',operator:'#cbd5e1',power:'#fde047',other:'#cbd5e1'},
    edges:{data:'#93c5fd',control:'#fdba74',management:'#d8b4fe',update:'#6ee7b7',dependency:'#a6b5ce'} },
} as const;
export type GraphColors = (typeof GRAPH_THEMES)[GraphTheme];
export const RISK_COLORS:Record<string,string> = {critical:'#b91c1c',high:'#c2410c',medium:'#92400e',low:'#047857',unknown:'#475569'};
export const riskColor = (level:string) => RISK_COLORS[level]??RISK_COLORS.unknown;
export const riskStrokeColor=(level:string,theme:GraphTheme)=>theme==='light'?riskColor(level):({critical:'#fda4af',high:'#fdba74',medium:'#fcd34d',low:'#6ee7b7',unknown:'#cbd5e1'} as Record<string,string>)[level]??'#cbd5e1';
export const typeColor = (kind:string, theme:GraphTheme) => (GRAPH_THEMES[theme].types as Record<string,string>)[kind]??GRAPH_THEMES[theme].types.other;

// Silhouettes share a fixed bounding box so changing the presentation never moves assets.
export const NODE_SHAPES:Record<string,string> = {
  plc:'M12 0H204L216 12V96L204 108H12L0 96V12Z',
  sensor:'M40 0H176A40 40 0 0 1 216 40V68A40 40 0 0 1 176 108H40A40 40 0 0 1 0 68V40A40 40 0 0 1 40 0Z',
  drive:'M20 0H196L216 20V88L196 108H20L0 88V20Z',
  actuator:'M18 0H216L198 108H0Z',
  computer:'M12 0H204Q216 0 216 12V86Q216 96 204 96H132V102H158V108H58V102H84V96H12Q0 96 0 84V12Q0 0 12 0Z',
  software:'M12 12H58L70 0H204Q216 0 216 12V96Q216 108 204 108H12Q0 108 0 96V24Q0 12 12 12Z',
  network:'M24 0H192L216 24V84L192 108H24L0 84V24Z',
  safety:'M12 0H204Q216 0 216 12V70Q216 91 108 108Q0 91 0 70V12Q0 0 12 0Z',
  datastore:'M0 16C0 -5 216 -5 216 16V90C216 114 0 114 0 90Z',
  service:'M24 26C18 4 57 -9 76 9C93 -8 129 -1 138 14C175 -2 206 13 201 36C229 46 219 101 194 108H25C-7 108 -12 47 15 38Z',
  external:'M14 0H202Q216 0 216 14V94Q216 108 202 108H14Q0 108 0 94V14Q0 0 14 0Z',
  identity:'M14 0H70L82 10H134L146 0H202Q216 0 216 14V94Q216 108 202 108H14Q0 108 0 94V14Q0 0 14 0Z',
  operator:'M28 0H188Q216 0 216 28V80Q216 108 188 108H28Q0 108 0 80V28Q0 0 28 0Z',
  power:'M14 0H202L216 14V94L202 108H14L0 94V14Z',
  other:'M14 0H202Q216 0 216 14V94Q216 108 202 108H14Q0 108 0 94V14Q0 0 14 0Z',
};
export const NODE_ICONS:Record<string,string> = {
  plc:'M3 5H21V19H3ZM7 9V15M11 9V15M15 9H18M15 12H18M15 15H18M6 2V5M12 2V5M18 2V5M6 19V22M12 19V22M18 19V22',
  sensor:'M12 9A3 3 0 1 0 12 15A3 3 0 1 0 12 9M6 6A9 9 0 0 0 6 18M18 6A9 9 0 0 1 18 18M3 3A13 13 0 0 0 3 21M21 3A13 13 0 0 1 21 21',
  drive:'M12 3A9 9 0 1 0 12 21A9 9 0 1 0 12 3M5 10L8 16L12 8L16 16L19 10M12 0V3M12 21V24',
  actuator:'M3 20H13M6 20V16L11 12L8 8L12 4L17 9L14 12L19 16M19 13V19M16 16H22M10 2L14 6',
  computer:'M2 3H22V17H2ZM8 21H16M12 17V21M6 7H12M6 10H17',
  software:'M3 4H21V20H3ZM3 8H21M9 11L6 14L9 17M15 11L18 14L15 17',
  network:'M4 3H20V9H4ZM4 15H20V21H4ZM7 6H8M7 18H8M12 9V15M2 12H22M12 1V3',
  safety:'M12 2L21 6V12C21 17 17 21 12 23C7 21 3 17 3 12V6ZM8 12L11 15L17 8',
  datastore:'M3 6C3 1 21 1 21 6C21 11 3 11 3 6M3 6V18C3 23 21 23 21 18V6M3 12C3 17 21 17 21 12',
  service:'M5 19C-1 19 0 10 5 10C3 4 13 0 16 7C22 5 26 15 20 19ZM8 13L11 16L17 10',
  external:'M13 3H21V11M21 3L11 13M9 5H3V21H19V15',
  identity:'M12 3A4 4 0 1 0 12 11A4 4 0 1 0 12 3M4 21V19C4 11 20 11 20 19V21M17 7H23M20 4V10',
  operator:'M12 2A4 4 0 1 0 12 10A4 4 0 1 0 12 2M4 23V19C4 10 20 10 20 19V23',
  power:'M13 1L4 14H11L10 23L21 9H14Z',
  other:'M12 2L22 7V17L12 22L2 17V7ZM2 7L12 12L22 7M12 12V22',
};

export function connectionGeometry(model:VisualComposition, source:string, target:string, lane=0) {
  const a=model.components.find(n=>n.key===source)?.position??{x:0,y:0};
  const b=model.components.find(n=>n.key===target)?.position??{x:0,y:0};
  if(source===target)return {path:`M ${a.x+NODE_WIDTH} ${a.y+24} C ${a.x+NODE_WIDTH+100} ${a.y-40} ${a.x+NODE_WIDTH+100} ${a.y+NODE_HEIGHT+40} ${a.x+NODE_WIDTH} ${a.y+NODE_HEIGHT-24}`,label:{x:a.x+NODE_WIDTH+76,y:a.y+NODE_HEIGHT/2}};
  const ac={x:a.x+NODE_WIDTH/2,y:a.y+NODE_HEIGHT/2},bc={x:b.x+NODE_WIDTH/2,y:b.y+NODE_HEIGHT/2};
  const horizontal=Math.abs(bc.x-ac.x)/NODE_WIDTH>=Math.abs(bc.y-ac.y)/NODE_HEIGHT;
  const direction=horizontal?(bc.x>=ac.x?1:-1):(bc.y>=ac.y?1:-1);
  const start={x:ac.x+(horizontal?direction*(NODE_WIDTH/2+3):lane),y:ac.y+(horizontal?lane:direction*(NODE_HEIGHT/2+3))};
  const end={x:bc.x-(horizontal?direction*(NODE_WIDTH/2+3):-lane),y:bc.y-(horizontal?-lane:direction*(NODE_HEIGHT/2+3))};
  const bend=Math.max(40,Math.min(180,(horizontal?Math.abs(end.x-start.x):Math.abs(end.y-start.y))*.5));
  const c1={x:start.x+(horizontal?direction*bend:0),y:start.y+(horizontal?0:direction*bend)};
  const c2={x:end.x-(horizontal?direction*bend:0),y:end.y-(horizontal?0:direction*bend)};
  const label={x:(start.x+3*c1.x+3*c2.x+end.x)/8,y:(start.y+3*c1.y+3*c2.y+end.y)/8};
  return {path:`M ${start.x} ${start.y} C ${c1.x} ${c1.y} ${c2.x} ${c2.y} ${end.x} ${end.y}`,label};
}
export function graphBounds(points:(ModelPoint&{width:number;height:number})[],padding=50){
  if(!points.length)return {x:0,y:0,width:1200,height:800};
  const x=Math.min(...points.map(p=>p.x))-padding,y=Math.min(...points.map(p=>p.y))-padding;
  return {x,y,width:Math.max(...points.map(p=>p.x+p.width))-x+padding,height:Math.max(...points.map(p=>p.y+p.height))-y+padding};
}
