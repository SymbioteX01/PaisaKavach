import { z } from 'zod';

export const MAX_CHECK_LENGTH = 4000;

export const checkFormSchema = z.object({
  text: z
    .string()
    .trim()
    .min(1, 'Please paste a message or UPI ID before checking.')
    .max(MAX_CHECK_LENGTH, `Please keep text under ${MAX_CHECK_LENGTH} characters.`),
  input_kind: z.enum(['message', 'upi_id']),
});

export const customCaseSchema = z.object({
  title: z.string().trim().min(3, 'Enter a short title (at least 3 characters).').max(120),
  victim_name: z.string().trim().min(2, 'Enter a demo name.').max(80),
  disputed_rupees: z
    .string()
    .trim()
    .regex(/^\d{1,7}$/, 'Enter a whole rupee amount between 1 and 99,99,999.'),
});

export const holdDecisionSchema = z.object({
  reviewer_label: z.string().trim().min(2, 'Enter your demo reviewer name.').max(80),
  note: z.string().trim().max(400).optional(),
});
