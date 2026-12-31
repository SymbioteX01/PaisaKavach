/** Shared restrained motion presets respecting reduced-motion preferences. */

export const springTap = {
  type: 'spring' as const,
  stiffness: 420,
  damping: 26,
};

export const pageVariants = {
  initial: { opacity: 0, y: 12 },
  animate: { opacity: 1, y: 0 },
  exit: { opacity: 0, y: -8 },
};

export const cardEntrance = (index = 0) => ({
  initial: { opacity: 0, y: 14 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.28, delay: Math.min(index * 0.05, 0.25), ease: 'easeOut' as const },
});
