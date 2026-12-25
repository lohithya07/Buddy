import {
  Bus,
  CircleEllipsis,
  Film,
  GraduationCap,
  HeartPulse,
  ReceiptText,
  ShoppingBag,
  Utensils,
} from 'lucide-react'

// One place for category colours and icons, matching the palette.
export const CATEGORY_META = {
  Food: { color: '#8B82D9', tint: '#EDEAFB', icon: Utensils },
  Transport: { color: '#4F8EF7', tint: '#E6F0FE', icon: Bus },
  Education: { color: '#2FA98E', tint: '#E2F5EF', icon: GraduationCap },
  Shopping: { color: '#F2994A', tint: '#FEF0E1', icon: ShoppingBag },
  Entertainment: { color: '#E06C9F', tint: '#FCE9F2', icon: Film },
  Healthcare: { color: '#3FBF8F', tint: '#E3F7EE', icon: HeartPulse },
  Bills: { color: '#6C7A93', tint: '#EBEEF4', icon: ReceiptText },
  Other: { color: '#A7AEBF', tint: '#EFF1F6', icon: CircleEllipsis },
}

export const DEFAULT_CATEGORY_META = CATEGORY_META.Other

export function categoryMeta(name) {
  return CATEGORY_META[name] || DEFAULT_CATEGORY_META
}

export const INSIGHT_META = {
  recurring: { label: 'Repeated expense', color: '#8B82D9', tint: '#EDEAFB' },
  change: { label: 'Change this week', color: '#F2994A', tint: '#FEF0E1' },
  positive: { label: 'Positive note', color: '#2FA98E', tint: '#E2F5EF' },
  empty: { label: 'Getting started', color: '#6C7A93', tint: '#EBEEF4' },
}
