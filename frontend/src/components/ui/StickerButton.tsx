import type { ButtonHTMLAttributes, ReactNode } from 'react';

type ButtonVariant = 'blue' | 'yellow' | 'green' | 'coral' | 'white';

const variantStyles: Record<ButtonVariant, string> = {
  blue: 'bg-[#2F6BFF] text-white hover:bg-[#2357D8]',
  yellow: 'bg-[#FFC531] text-[#17245C] hover:bg-[#F5B718]',
  green: 'bg-[#16B978] text-white hover:bg-[#129C65]',
  coral: 'bg-[#FF6B5E] text-white hover:bg-[#EE5649]',
  white: 'bg-white text-[#17245C] hover:bg-[#E8F2FF]',
};

export function StickerButton({
  variant = 'blue',
  className = '',
  children,
  type = 'button',
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: ButtonVariant;
  children: ReactNode;
}) {
  return (
    <button
      type={type}
      className={`sticker-btn inline-flex items-center justify-center gap-2 px-5 py-3 text-base leading-none ${variantStyles[variant]} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}
