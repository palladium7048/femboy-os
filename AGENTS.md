# Femboy OS

NixOS-дистрибутив с ассистентом Nixi. **Сначала прочитай [docs/HANDOFF.md](docs/HANDOFF.md)**: там состояние,
что не сделано, команды проверки и уже пойманные грабли.

- Язык общения — русский.
- Тесты: `python3 -m unittest tests.test_installer tests.test_nixi`.
- Nix на хосте: `export NIX_CONFIG="experimental-features = nix-command flakes"`.
- Не использовать `pkill -f`/`pgrep -f` с текстом собственной команды; перед сборкой ISO проверить `df -h /` (нужно ≥ 12 ГБ).
- Запись на USB — только после явного подтверждения устройства владельцем.
