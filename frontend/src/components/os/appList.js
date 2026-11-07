import { lazy } from "react";
import { MessageSquareText, Network, Boxes, FolderCode, ShieldCheck, KeyRound, BookOpenText, BrainCircuit, PiggyBank, Cpu, MonitorSmartphone, Settings2, Factory, Globe } from "lucide-react";

export const APPS = [
  { key: "marin", title: "MARIN", component: "01 · chat & voice", icon: MessageSquareText, C: lazy(() => import("../apps/Marin")), size: [760, 560] },
  { key: "orchestra", title: "ORCHESTRA", component: "11 · task monitor", icon: Network, C: lazy(() => import("../apps/Orchestra")), size: [880, 600] },
  { key: "registry", title: "Agent Registry", component: "23 components", icon: Boxes, C: lazy(() => import("../apps/Registry")), size: [900, 600] },
  { key: "files", title: "Workspace", component: "file workspace", icon: FolderCode, C: lazy(() => import("../apps/Files")), size: [900, 580] },
  { key: "security", title: "Security Center", component: "07 · 08 · 19", icon: ShieldCheck, C: lazy(() => import("../apps/Security")), size: [860, 580] },
  { key: "vault", title: "VAULT", component: "12 · secrets", icon: KeyRound, C: lazy(() => import("../apps/Vault")), size: [640, 520] },
  { key: "doc1", title: "DOC1", component: "02 · continuity", icon: BookOpenText, C: lazy(() => import("../apps/Doc1")), size: [880, 580] },
  { key: "memory", title: "MEMORY", component: "06 · knowledge", icon: BrainCircuit, C: lazy(() => import("../apps/Memory")), size: [600, 520] },
  { key: "browser", title: "NYLEZ Browser", component: "21 · web reader", icon: Globe, C: lazy(() => import("../apps/Browser")), size: [760, 560] },
  { key: "factory", title: "CREATE5", component: "14 · 15 · agents", icon: Factory, C: lazy(() => import("../apps/Factory")), size: [760, 560] },
  { key: "piggybank", title: "PIGGYBANK", component: "10 · usage", icon: PiggyBank, C: lazy(() => import("../apps/PiggyBank")), size: [680, 520] },
  { key: "bootcoder", title: "Bootcoder", component: "13 · native OS", icon: Cpu, C: lazy(() => import("../apps/Bootcoder")), size: [900, 600] },
  { key: "devices", title: "Devices", component: "18 · device manager", icon: MonitorSmartphone, C: lazy(() => import("../apps/Devices")), size: [620, 480] },
  { key: "settings", title: "Settings", component: "system", icon: Settings2, C: lazy(() => import("../apps/Settings")), size: [720, 580] },
];

export const APP_BY_KEY = Object.fromEntries(APPS.map((a) => [a.key, a]));
