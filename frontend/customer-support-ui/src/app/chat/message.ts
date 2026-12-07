export interface Message {
    sender: 'user' | 'bot';
    text: string;
    sources?: string[];
}