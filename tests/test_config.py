from video_factory.config import ConfigError, validate_config


def valid_config():
    return {"production": {"videos_per_day": 3, "output_dir": "output"}}


def test_valid_config():
    validate_config(valid_config())


def test_rejects_more_than_three_videos():
    config = valid_config()
    config["production"]["videos_per_day"] = 4
    try:
        validate_config(config)
    except ConfigError as exc:
        assert "between 1 and 3" in str(exc)
    else:
        raise AssertionError("Expected ConfigError")


def test_rejects_missing_output_directory():
    config = {"production": {"videos_per_day": 3}}
    try:
        validate_config(config)
    except ConfigError as exc:
        assert "output_dir" in str(exc)
    else:
        raise AssertionError("Expected ConfigError")
