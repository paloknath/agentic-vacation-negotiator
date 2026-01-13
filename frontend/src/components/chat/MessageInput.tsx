import React, { useState, useRef, useEffect } from 'react';
import './MessageInput.css';
import { Button } from '../common/Button';

interface MessageInputProps {
    onSend: (message: string) => void;
    disabled?: boolean;
    placeholder?: string;
}

export const MessageInput: React.FC<MessageInputProps> = ({
    onSend,
    disabled = false,
    placeholder = 'Describe your ideal vacation...',
}) => {
    const [message, setMessage] = useState('');
    const textareaRef = useRef<HTMLTextAreaElement>(null);

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        if (message.trim() && !disabled) {
            onSend(message.trim());
            setMessage('');
        }
    };

    const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSubmit(e);
        }
    };

    // Auto-resize textarea
    useEffect(() => {
        if (textareaRef.current) {
            textareaRef.current.style.height = 'auto';
            textareaRef.current.style.height = `${textareaRef.current.scrollHeight}px`;
        }
    }, [message]);

    return (
        <form className="message-input-form" onSubmit={handleSubmit}>
            <div className="message-input-container glass">
                <textarea
                    ref={textareaRef}
                    className="message-input-textarea"
                    value={message}
                    onChange={(e) => setMessage(e.target.value)}
                    onKeyDown={handleKeyDown}
                    placeholder={placeholder}
                    disabled={disabled}
                    rows={1}
                />
                <Button
                    type="submit"
                    variant="primary"
                    size="md"
                    disabled={disabled || !message.trim()}
                >
                    Send
                </Button>
            </div>
            <div className="message-input-hint">
                Press Enter to send, Shift+Enter for new line
            </div>
        </form>
    );
};
