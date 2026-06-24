import type { Citation } from "./chat";

export type MultipleChoiceQuestion = {
  questionId: string;
  question: string;
  options: Record<"A" | "B" | "C" | "D", string>;
  correctOption: "A" | "B" | "C" | "D";
  citations: Citation[];
};

export type EssayQuestion = {
  questionId: string;
  question: string;
  citations: Citation[];
};

export type DetailedAnswer = {
  questionId: string;
  answer: string;
  citations: Citation[];
};

export type ExamResponse = {
  title: string;
  sectionA: MultipleChoiceQuestion[];
  sectionB: EssayQuestion[];
  sectionC: DetailedAnswer[];
  citations: Citation[];
  insufficientMaterial: boolean;
  message?: string | null;
  markdown: string;
  routedThroughAdk: boolean;
};

