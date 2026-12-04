from django.utils.text import slugify


def unique_slugify(instance, source, slug_field="slug"):
    """Return a slug for `source` that is unique for this model."""
    model = instance.__class__
    max_length = model._meta.get_field(slug_field).max_length
    base = (slugify(source) or "item")[:max_length]
    slug = base
    counter = 2
    others = model._default_manager.exclude(pk=instance.pk)
    while others.filter(**{slug_field: slug}).exists():
        suffix = f"-{counter}"
        slug = f"{base[: max_length - len(suffix)]}{suffix}"
        counter += 1
    return slug
