"use client";

import { Mic, MicOff } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";

interface Props {
  onTranscript: (text: string) => void;
  onFinalTranscript: (text: string) => void;
}

/* Web Speech API — free, browser-native STT */
export function VoiceInput({ onTranscript, onFinalTranscript }: Props) {
  const [listening, setListening] = useState(false);
  const [supported, setSupported] = useState(true);
  const [liveText, setLiveText] = useState("");
  const recognitionRef = useRef<SpeechRecognition | null>(null);

  useEffect(() => {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) {
      setSupported(false);
      return;
    }
    const rec = new SR();
    rec.continuous = true;
    rec.interimResults = true;
    rec.lang = "en-US";

    rec.onresult = (event: SpeechRecognitionEvent) => {
      let interim = "";
      let final = "";
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const t = event.results[i][0].transcript;
        if (event.results[i].isFinal) final += t;
        else interim += t;
      }
      const combined = final || interim;
      setLiveText(combined);
      onTranscript(combined);
      if (final) onFinalTranscript(final);
    };

    rec.onerror = () => setListening(false);
    rec.onend = () => setListening(false);
    recognitionRef.current = rec;
  }, [onTranscript, onFinalTranscript]);

  const toggle = useCallback(() => {
    const rec = recognitionRef.current;
    if (!rec) return;
    if (listening) {
      rec.stop();
      setListening(false);
      setLiveText("");
    } else {
      setLiveText("");
      rec.start();
      setListening(true);
    }
  }, [listening]);

  if (!supported) return null;

  return (
    <button
      type="button"
      className={`btn btn-secondary btn-icon voice-btn ${listening ? "listening" : ""}`}
        onClick={toggle}
        title={listening ? "Stop listening" : "Start voice input"}
      >
        {listening ? <MicOff size={18} /> : <Mic size={18} />}
    </button>
  );
}
