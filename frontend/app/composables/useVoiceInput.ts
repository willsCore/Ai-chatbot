interface SpeechRecognitionResultEvent {
  results: {
    [index: number]: {
      [index: number]: {
        transcript: string
      }
    }
  }
}

interface SpeechRecognitionInstance {
  lang: string
  interimResults: boolean
  onresult: ((event: SpeechRecognitionResultEvent) => void) | null
  onerror: (() => void) | null
  onend: (() => void) | null
  start: () => void
  stop: () => void
}

type SpeechRecognitionConstructor = new () => SpeechRecognitionInstance

export function useVoiceInput(onTranscript: (text: string) => void) {
  const toast = useToast()
  const listening = ref(false)
  let recognition: SpeechRecognitionInstance | null = null

  function getSpeechRecognition(): SpeechRecognitionConstructor | null {
    if (!import.meta.client) {
      return null
    }
    const win = window as unknown as {
      SpeechRecognition?: SpeechRecognitionConstructor
      webkitSpeechRecognition?: SpeechRecognitionConstructor
    }
    return win.SpeechRecognition || win.webkitSpeechRecognition || null
  }

  function stop() {
    if (recognition && listening.value) {
      try {
        recognition.stop()
      } catch {
        // Ignore stop errors if recognition already ended
      }
    }
    listening.value = false
  }

  function toggle() {
    const SR = getSpeechRecognition()
    if (!SR) {
      toast.add({
        title: 'Voice input requires Chrome or Edge',
        color: 'warning'
      })
      return
    }

    if (listening.value) {
      stop()
      return
    }

    recognition = new SR()
    recognition.lang = 'en-US'
    recognition.interimResults = false
    recognition.onresult = (event) => {
      const transcript = event.results?.[0]?.[0]?.transcript?.trim()
      if (transcript) {
        onTranscript(transcript)
      }
    }
    recognition.onerror = () => {
      listening.value = false
      toast.add({
        title: 'Could not hear you. Check microphone permission.',
        color: 'error'
      })
    }
    recognition.onend = () => {
      listening.value = false
    }

    try {
      recognition.start()
      listening.value = true
    } catch {
      listening.value = false
    }
  }

  onUnmounted(() => {
    stop()
  })

  return {
    listening,
    toggle,
    stop
  }
}
