from vis import *


def _codec(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 20, 420, 150, '', '', 'mute'),
        (40, 40, 180, 56, t('Konwerter', 'Converter'), t('obiekt → json/plain', 'object → json/plain'), ''),
        (240, 40, 180, 56, t('Kodek', 'Codec'), t('AES-GCM, klucz', 'AES-GCM, key'), 'acc'),
        (40, 110, 380, 44, t('Klient i workery (Twoja sieć)', 'Client and workers (your network)'), '', 'mute'),
        (560, 40, 380, 70, t('Serwer Temporal', 'Temporal server'), t('historia: binary/encrypted, atrybuty jawnie', 'history: binary/encrypted, attributes in clear'), 'pri'),
        (40, 230, 380, 60, t('Serwer kodeka (Twoja sieć)', 'Codec server (your network)'), t('ten sam kodek i klucz', 'same codec and key'), 'acc'),
        (560, 230, 380, 60, 'CLI / Web UI', t('--codec-endpoint lub ustawienia', '--codec-endpoint or settings'), ''),
    ]
    lines = [
        ('M222 68H238', '', 0, 0),
        ('M422 68H558', t('szyfrogram', 'ciphertext'), 490, 60),
        ('M750 112V228', t('pobiera historię', 'fetches history'), 820, 175, ''),
        ('M558 260H422', t('/decode', '/decode'), 490, 252),
    ]
    return flow(960, 305, boxes, lines,
        t('Klucz istnieje tylko w Twojej sieci: w workerach, kliencie i serwerze kodeka. Serwer Temporala przechowuje szyfrogram, a CLI i Web UI po pobraniu historii same proszą serwer kodeka o odszyfrowanie.',
          'The key exists only in your network: in the workers, the client and the codec server. The Temporal server stores ciphertext, and after fetching the history the CLI and Web UI ask the codec server to decrypt it themselves.'))


VIS = [
    (3, 1, _codec(True), _codec(False)),
]
