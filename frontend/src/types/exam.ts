import type { Citation } from "./chat";

export type Difficulty = "easy" | "medium" | "application" | string;
export type OptionKey = "A" | "B" | "C" | "D";

export type QuestionExplanation = {
  correct: string;
  incorrect: Partial<Record<OptionKey, string>>;
  keyTakeaway: string;
};

export type MultipleChoiceQuestion = {
  questionId: string;
  difficulty?: Difficulty;
  learningObjective?: string;
  question: string;
  options: Record<OptionKey, string>;
  correctOption: OptionKey;
  explanation?: QuestionExplanation | null;
  citations: Citation[];
};

export type EssayQuestion = {
  questionId: string;
  difficulty?: Difficulty;
  learningObjective?: string;
  question: string;
  outline?: string[];
  keyPoints?: string[];
  sampleAnswer?: string | null;
  citations: Citation[];
};

export type DetailedAnswer = {
  questionId: string;
  answer: string;
  explanation?: QuestionExplanation | null;
  outline?: string[];
  keyPoints?: string[];
  sampleAnswer?: string | null;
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

export type Flashcard = {
  cardId: string;
  difficulty?: Difficulty;
  learningObjective?: string;
  front: string;
  back: string;
  keyPoints?: string[];
  memoryHint?: string | null;
  citations: Citation[];
};

export type FlashcardSetResponse = {
  title: string;
  flashcards: Flashcard[];
  citations: Citation[];
  insufficientMaterial: boolean;
  message?: string | null;
  routedThroughAdk: boolean;
};

export type AdaptiveQuizQuestion = {
  questionId: string;
  difficulty?: Difficulty;
  learningObjective?: string;
  prompt: string;
  options: Record<OptionKey, string>;
  correctOption: OptionKey;
  explanation?: QuestionExplanation | null;
  citations: Citation[];
  focusReason: string;
  sourceWeakness?: string | null;
  reviewTip?: string | null;
};

export type AdaptiveQuizResponse = {
  title: string;
  questions: AdaptiveQuizQuestion[];
  citations: Citation[];
  focus: "general_review" | "weak_sources" | string;
  insufficientMaterial: boolean;
  message?: string | null;
  routedThroughAdk: boolean;
};

export type AdaptiveQuizAttempt = {
  questionId: string;
  chunkId: string;
  selectedOption?: OptionKey;
  correct: boolean;
};

export type ExamExportFormat = "markdown" | "docx" | "html";
