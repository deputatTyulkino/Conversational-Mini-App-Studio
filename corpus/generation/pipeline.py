import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from contextlib import contextmanager


ROOT = Path(__file__).resolve().parent
SINGLE_LABELS = ("research_board", "project_planner", "data_explorer", "none")
ASK_PAIRS = (
    ("data_explorer", "project_planner"),
    ("data_explorer", "research_board"),
    ("project_planner", "research_board"),
)
ACTIONS = tuple((label, ()) for label in SINGLE_LABELS) + tuple(
    ("ask", pair) for pair in ASK_PAIRS
)
QUOTAS = {
    1: (18, 17, 18, 15, 2, 2, 3),
    0: (17, 18, 17, 15, 3, 3, 2),
}
BATCH_FILENAME = re.compile(r"batch_([0-9]{3})\.jsonl")


class PipelineError(Exception):
    pass


class ValidationError(PipelineError):
    pass


def batch_name(number):
    return f"batch_{number:03d}"


def normalized(text):
    return " ".join(text.casefold().split())


def reject_json_constant(value):
    raise ValueError(f"Недопустимое значение JSON {value}")


def unique_json_keys(items):
    row = {}
    for key, value in items:
        if key in row:
            raise ValueError(f"повторяющийся ключ JSON {key!r}")
        row[key] = value
    return row


def json_objects(contents):
    rows = []
    errors = []
    for line_number, line in enumerate(contents.split("\n"), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(
                line, parse_constant=reject_json_constant, object_pairs_hook=unique_json_keys
            )
            if not isinstance(row, dict):
                raise ValueError("ожидается JSON-объект")
        except (ValueError, RecursionError) as error:
            errors.append(f"строка {line_number}: {error}")
        else:
            rows.append((line_number, row))
    return rows, errors


def check_action(row):
    label, pair = row.get("label"), row.get("pair")
    if not isinstance(label, str) or label not in (*SINGLE_LABELS, "ask"):
        raise ValueError("label должен быть одной из пяти допустимых меток")
    if not isinstance(pair, list) or not all(isinstance(item, str) for item in pair):
        raise ValueError("pair должен быть массивом строк")
    action = label, tuple(pair)
    if action not in ACTIONS:
        raise ValueError(f"недопустимая пара {pair!r} для {label}")
    return action


def validate_batch(contents, number, other_texts=None):
    rows, errors = json_objects(contents)
    count = sum(bool(line.strip()) for line in contents.split("\n"))
    if count != 75:
        errors.append(f"непустых записей {count}, ожидается 75")

    scenario_pattern = re.compile(rf"b{number:03d}_s[0-9]{{2,}}")
    action_lines = defaultdict(list)
    short_lines = []
    text_lines = {}
    for line_number, row in rows:
        scenario = row.get("scenario_id")
        if not isinstance(scenario, str) or not scenario_pattern.fullmatch(scenario):
            errors.append(f"строка {line_number}: ожидается scenario_id вида b{number:03d}_s01")
        try:
            action_lines[check_action(row)].append(line_number)
        except ValueError as error:
            errors.append(f"строка {line_number}: {error}")

        message = row.get("text")
        if not isinstance(message, str) or not message.split():
            errors.append(f"строка {line_number}: text должен быть непустой строкой")
            continue
        if len(message.split()) <= 3:
            short_lines.append(line_number)
        key = normalized(message)
        if key in text_lines:
            errors.append(f"строка {line_number}: повтор строки {text_lines[key]}")
        else:
            text_lines[key] = line_number
        if other_texts and key in other_texts:
            locations = ", ".join(
                f"партии {other_number:03d}, строка {other_line}"
                for other_number, other_line in other_texts[key]
            )
            errors.append(f"строка {line_number}: повтор в {locations}")

    for action, expected in zip(ACTIONS, QUOTAS[number % 2], strict=True):
        lines = action_lines[action]
        if len(lines) != expected:
            label, pair = action
            name = f"{label}({'+'.join(pair)})" if pair else label
            locations = ", ".join(map(str, lines)) or "нет"
            errors.append(f"квота {name}: {len(lines)} вместо {expected} (строки: {locations})")
    if number <= 28 and not 15 <= len(short_lines) <= 20:
        locations = ", ".join(map(str, short_lines)) or "нет"
        errors.append(f"коротких текстов {len(short_lines)} вместо 15–20 (строки: {locations})")
    if errors:
        raise ValidationError(f"Партия {number:03d}:\n  " + "\n  ".join(errors))
    return rows


def read_batch(path, number):
    try:
        return path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as error:
        raise ValidationError(f"Партия {number:03d}: не удалось прочитать {path}: {error}") from error


def index_other_batches(raw_dir, number):
    index = defaultdict(list)
    for path in sorted(raw_dir.glob("batch_*.jsonl")):
        match = BATCH_FILENAME.fullmatch(path.name)
        if not match:
            continue
        other_number = int(match[1])
        if other_number == number or not 1 <= other_number <= 120:
            continue
        try:
            rows = validate_batch(read_batch(path, other_number), other_number)
        except ValidationError:
            # Only structurally valid raw batches participate in cross-batch checks.
            continue
        for line_number, row in rows:
            index[normalized(row["text"])].append((other_number, line_number))
    return index


def validate_existing(raw_dir, number):
    path = raw_dir / f"{batch_name(number)}.jsonl"
    return validate_batch(read_batch(path, number), number, index_other_batches(raw_dir, number))


def jsonl(rows):
    return "".join(
        json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows
    )


def atomic_write(path, contents, encoding="utf-8", *, replace=True):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
        temporary_path = Path(temporary.name)
    try:
        temporary_path.write_bytes(contents.encode(encoding))
        if replace:
            temporary_path.replace(path)
        elif os.name == "nt":
            temporary_path.rename(path)
        else:
            os.link(temporary_path, path)
    finally:
        temporary_path.unlink(missing_ok=True)


@contextmanager
def publication_lock(directory):
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / ".pipeline.lock").open("a+b") as lock:
        try:
            if os.name == "nt":
                import msvcrt

                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise PipelineError(f"Другой процесс записывает данные в {directory}") from error
        # Closing the handle releases the lock even if publishing raises.
        yield


def find_codex():
    configured = os.environ.get("CODEX_CLI")
    if configured:
        path = Path(configured).expanduser().resolve()
        if path.is_file() and (os.name != "nt" or path.suffix.lower() == ".exe"):
            return str(path)
        raise PipelineError(f"CODEX_CLI должен указывать на исполняемый файл Codex: {path}")

    executable = shutil.which("codex.exe" if os.name == "nt" else "codex")
    if executable:
        return str(Path(executable).resolve())
    if os.name == "nt":
        vendor = Path(os.environ.get("APPDATA", "")) / "npm/node_modules/@openai/codex/node_modules"
        releases = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
        releases /= "packages/app-server-daemon/releases"
        installations = sorted(
            releases.glob("*/bin/codex.exe"),
            key=lambda path: tuple(map(int, re.findall(r"[0-9]+", path.parents[1].name))),
            reverse=True,
        )
        for path in (*sorted(vendor.glob("@openai/codex-win32-*/vendor/*/bin/codex.exe")),
                     *installations):
            if path.is_file():
                return str(path.resolve())
    raise PipelineError("Codex CLI не найден. Добавьте codex в PATH или задайте CODEX_CLI.")


def run_codex(prompt, model, number):
    executable = find_codex()
    with tempfile.TemporaryDirectory(prefix="mini-app-pipeline-") as directory:
        temporary = Path(directory)
        work_dir = temporary / "work"
        work_dir.mkdir()
        output = temporary / "last-message.txt"
        command = [
            executable, "exec", "--ephemeral", "--sandbox", "read-only",
            "--skip-git-repo-check", "--ignore-user-config", "--ignore-rules",
            "-c", 'approval_policy="never"', "--model", model, "--json", "-o", str(output), "-",
        ]
        try:
            result = subprocess.run(
                command, cwd=work_dir, input=prompt.encode("utf-8"), capture_output=True
            )
        except OSError as error:
            raise PipelineError(f"Партия {number:03d}: не удалось запустить Codex: {error}") from error

        failures = []
        for line in result.stdout.decode("utf-8", errors="replace").splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if isinstance(event, dict) and event.get("type") in {"turn.failed", "error"}:
                failures.append(event.get("error") or event.get("message") or event["type"])
        if result.returncode or failures:
            details = [*result.stderr.decode("utf-8", errors="replace").splitlines(), *map(str, failures)]
            diagnostic = "\n  ".join(details[-12:])
            raise PipelineError(
                f"Партия {number:03d}: ошибка Codex ({model}, код {result.returncode}).\n  {diagnostic}"
            )
        return output.read_text(encoding="utf-8-sig") if output.exists() else ""


def generator_prompt(root, scenarios):
    prompt = (root / "generator.md").read_text(encoding="utf-8-sig")
    prompt = prompt.replace("Выдай один блок кода JSONL.", "Выдай JSONL без ограждения Markdown.")
    prompt = prompt.partition("При команде «Партия N» сгенерируй одну партию и запиши её непосредственно")[0]
    prompt += (
        "\n\nВерни в последнем ответе только 75 строк JSONL без Markdown и пояснений. "
        "Используй входные данные из этого сообщения. Не открывай и не создавай файлы."
    )
    path = scenarios if scenarios is not None else root / "scenarios.md"
    if scenarios is not None or path.exists():
        if not path.is_file():
            raise PipelineError(f"Файл сценариев не найден: {path}")
        prompt += "\n\nСЦЕНАРИИ ПРОЕКТА\n" + path.read_text(encoding="utf-8-sig")
    return prompt


def generate_batches(root, start, end, model, scenarios=None):
    base_prompt = generator_prompt(root, scenarios)
    raw_dir = root.parent / "synthetic_raw"
    for number in range(start, end + 1):
        path = raw_dir / f"{batch_name(number)}.jsonl"
        prefix = f"Партия {number:03d} ({number - start + 1}/{end - start + 1})"
        if path.exists():
            validate_existing(raw_dir, number)
            print(f"{prefix}: валидна, пропуск.", flush=True)
            continue

        initial_prompt = f"{base_prompt}\n\nПартия {number:03d}"
        known = index_other_batches(raw_dir, number)
        short_examples = sorted(text for text in known if len(text.split()) <= 3)
        initial_prompt += "\nУже использованные короткие реплики, избегай повторов:\n" + "\n".join(short_examples)
        prompt = initial_prompt
        repair_lines = {}
        for attempt in range(1, 4):
            print(f"{prefix}: генерация, попытка {attempt}/3.", flush=True)
            reply = run_codex(prompt, model, number)
            if repair_lines:
                replacements, errors = json_objects(reply)
                received = {}
                for _, item in replacements:
                    line, message = item.get("line"), item.get("text")
                    if (type(line) is not int or line not in repair_lines or line in received
                            or not isinstance(message, str) or not message.strip()):
                        errors.append("Недопустимая замена строки")
                        break
                    received[line] = message
                if errors or received.keys() != repair_lines.keys():
                    if attempt == 3:
                        raise ValidationError(f"{prefix}: неверный формат точечных замен")
                    prompt += "\nВерни ровно одну замену для каждого указанного номера."
                    continue
                lines = answer.split("\n")
                for line, message in received.items():
                    row = repair_lines[line].copy()
                    row["text"] = message
                    lines[line - 1] = json.dumps(row, ensure_ascii=False)
                answer = "\n".join(lines)
            else:
                answer = reply
            repair_lines = {}
            try:
                with publication_lock(raw_dir):
                    # A second run may have published while this model was running.
                    if path.exists():
                        validate_existing(raw_dir, number)
                        print(f"{prefix}: уже опубликована, пропуск.", flush=True)
                        break
                    rows = validate_batch(answer, number, index_other_batches(raw_dir, number))
                    try:
                        atomic_write(path, jsonl(row for _, row in rows), replace=False)
                    except FileExistsError:
                        validate_existing(raw_dir, number)
                        print(f"{prefix}: уже опубликована, пропуск.", flush=True)
                        break
            except ValidationError as error:
                if path.exists() or attempt == 3:
                    raise
                print(error, file=sys.stderr, flush=True)
                diagnostics = str(error).splitlines()[1:]
                duplicates = [re.fullmatch(r"  строка (\d+): повтор (?:строки|в партии) .+", d)
                              for d in diagnostics if not d.startswith("  коротких текстов ")]
                if diagnostics and all(duplicates):
                    rows_by_line = dict(json_objects(answer)[0])
                    repair_lines = {int(m[1]): rows_by_line[int(m[1])] for m in duplicates}
                    is_short = {n: len(row["text"].split()) <= 3 for n, row in rows_by_line.items()}
                    count = sum(is_short.values())
                    delta = min(20, max(15, count)) - count if number <= 28 else 0
                    if delta:
                        want_short = delta > 0
                        eligible = [n for n in rows_by_line if is_short[n] != want_short]
                        eligible.sort(key=lambda n: (rows_by_line[n]["label"] == "ask",
                                                     n not in repair_lines, len(rows_by_line[n]["text"])))
                        for n in eligible[:abs(delta)]:
                            repair_lines[n] = rows_by_line[n]
                            is_short[n] = want_short
                    prompt = (
                        f"{initial_prompt}\nРежим точечной правки. Верни только JSONL "
                        'в формате {"line":номер,"text":"новая реплика"} для перечисленных строк. '
                        "Сохрани смысл сценария и метку. Соблюдай число слов target_words, считая по пробелам. "
                        "Строки для замены:\n"
                        + jsonl(dict(row, line=line, target_words="1–3" if is_short[line] else "4+")
                                for line, row in repair_lines.items())
                    )
                    continue
                prompt = (
                    f"{initial_prompt}\n\nИсправь предыдущий ответ и верни полную партию {number:03d}. "
                    f"Диагностика проверки:\n{error}\n\nПредыдущий ответ:\n{answer}"
                )
            else:
                print(f"{prefix}: сохранено {len(rows)} записей.", flush=True)
                break


def validate_batches(root, start, end):
    raw_dir = root.parent / "synthetic_raw"
    failed = False
    for number in range(start, end + 1):
        try:
            rows = validate_existing(raw_dir, number)
        except ValidationError as error:
            failed = True
            print(error, file=sys.stderr, flush=True)
        else:
            print(f"Партия {number:03d}: валидна, {len(rows)} записей.", flush=True)
    return int(failed)


def read_review_source(path, number):
    rows, errors = json_objects(read_batch(path, number))
    for line_number, row in rows:
        message = row.get("text")
        if not isinstance(message, str) or not message.split():
            errors.append(f"строка {line_number}: text должен быть непустой строкой")
        try:
            check_action(row)
        except ValueError as error:
            errors.append(f"строка {line_number}: {error}")
    if not rows and not errors:
        errors.append("нет записей для разметки")
    if errors:
        raise ValidationError(f"Партия {number:03d}:\n  " + "\n  ".join(errors))
    return rows


def validate_review(contents, inputs, number):
    rows, errors = json_objects(contents)
    expected = {row["id"] for row in inputs}
    seen = {}
    answers = {}
    for line_number, row in rows:
        identifier = row.get("id")
        if not isinstance(identifier, str) or identifier not in expected:
            errors.append(f"строка {line_number}: неизвестный id {identifier!r}")
            continue
        if identifier in seen:
            errors.append(f"строка {line_number}: повтор id {identifier} из строки {seen[identifier]}")
            continue
        seen[identifier] = line_number
        try:
            check_action(row)
            if type(row.get("review")) is not bool:
                raise ValueError("review должен быть логическим значением")
            reason = row.get("reason")
            if not isinstance(reason, str) or not reason.strip():
                raise ValueError("reason должен быть непустой строкой")
        except ValueError as error:
            errors.append(f"строка {line_number} ({identifier}): {error}")
        else:
            answers[identifier] = {key: row[key] for key in ("id", "label", "pair", "review", "reason")}
    if missing := sorted(expected - seen.keys()):
        errors.append("отсутствуют ответы для ID " + ", ".join(missing))
    if errors:
        raise ValidationError(f"Партия {number:03d}, ответ разметчика:\n  " + "\n  ".join(errors))
    return answers


def review_metadata(inputs_jsonl, response, model):
    return {
        "model": model,
        "input_sha256": hashlib.sha256(inputs_jsonl.encode("utf-8")).hexdigest(),
        "answer_sha256": hashlib.sha256(response.encode("utf-8")).hexdigest(),
    }


def cached_review(path, meta_path, inputs, inputs_jsonl, model, number):
    try:
        with path.open(encoding="utf-8", newline="") as file:
            response = file.read()
        metadata = json.loads(meta_path.read_text(encoding="utf-8"))
        if metadata == review_metadata(inputs_jsonl, response, model):
            return validate_review(response, inputs, number)
    except (OSError, ValueError, ValidationError):
        pass
    return None


def comparison_csv(inputs, source, answers):
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(
        ["id", "text", "source_label", "source_pair", "astra_label", "astra_pair", "match", "review", "reason"]
    )
    counts = Counter()
    for item, (_, original) in zip(inputs, source, strict=True):
        answer = answers[item["id"]]
        match = check_action(original) == check_action(answer)
        counts[match] += 1
        writer.writerow([
            item["id"], item["text"], original["label"], json.dumps(original["pair"]),
            answer["label"], json.dumps(answer["pair"]), json.dumps(match),
            json.dumps(answer["review"]), answer["reason"],
        ])
    return buffer.getvalue(), counts[True], counts[False]


def review_batches(root, start, end, model):
    instructions = (root / "reviewer.md").read_text(encoding="utf-8-sig")
    raw_dir = root.parent / "synthetic_raw"
    review_dir = root.parent / "review"
    for number in range(start, end + 1):
        name = batch_name(number)
        source = read_review_source(raw_dir / f"{name}.jsonl", number)
        inputs = [
            {"id": f"b{number:03d}_r{ordinal:03d}", "text": row["text"]}
            for ordinal, (_, row) in enumerate(source, start=1)
        ]
        inputs_jsonl = jsonl(inputs)
        path = review_dir / f"{name}.jsonl"
        meta_path = review_dir / f"{name}_input.json"
        prefix = f"Партия {number:03d} ({number - start + 1}/{end - start + 1})"
        with publication_lock(review_dir):
            answers = cached_review(path, meta_path, inputs, inputs_jsonl, model, number)
            if answers is None:
                print(f"{prefix}: слепая разметка.", flush=True)
                response = run_codex(f"{instructions}\n\n{inputs_jsonl}", model, number)
                answers = validate_review(response, inputs, number)
                canonical = jsonl(answers[item["id"]] for item in inputs)
                atomic_write(path, canonical)
                metadata = review_metadata(inputs_jsonl, canonical, model)
                atomic_write(meta_path, json.dumps(metadata, indent=2) + "\n")
            else:
                print(f"{prefix}: использована сохранённая разметка.", flush=True)
            comparison, matches, mismatches = comparison_csv(inputs, source, answers)
            atomic_write(review_dir / f"{name}_comparison.csv", comparison, encoding="utf-8-sig")
        print(f"{prefix}: совпадений {matches}, расхождений {mismatches}.", flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Генерация и слепая переразметка корпуса.")
    commands = parser.add_subparsers(dest="command", required=True)
    for command, help_text in (
        ("generate", "Сгенерировать новые партии"),
        ("validate", "Проверить сохранённые партии"),
        ("review", "Провести слепую переразметку"),
    ):
        subparser = commands.add_parser(command, help=help_text)
        subparser.add_argument("--start", type=int, required=True)
        subparser.add_argument("--end", type=int, required=True)
        if command == "generate":
            subparser.add_argument("--model", default="gpt-6.2-sol")
            subparser.add_argument("--scenarios", type=Path)
        if command == "review":
            subparser.add_argument("--model", default="gpt-6.2-astra")
    args = parser.parse_args(argv)
    if not 1 <= args.start <= args.end <= 120:
        parser.error("ожидается диапазон 1 ≤ --start ≤ --end ≤ 120")

    try:
        if args.command == "generate":
            generate_batches(ROOT, args.start, args.end, args.model, args.scenarios)
        elif args.command == "validate":
            return validate_batches(ROOT, args.start, args.end)
        else:
            review_batches(ROOT, args.start, args.end, args.model)
    except (PipelineError, OSError, UnicodeError) as error:
        print(error, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Выполнение прервано.", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
