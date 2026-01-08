"""
Medicine Catalog Models

Platform-managed master catalog of medicines with:
- ATC (Anatomical Therapeutic Chemical) classification
- POM/P/GSL UK categories
- EMA authorization tracking
- Compliance rules (prescription requirements, controlled substances)
"""

import uuid
from django.db import models
from django.core.validators import MinValueValidator
from django.contrib.postgres.indexes import GinIndex


class ATCLevel1(models.TextChoices):
    """ATC Level 1 - Anatomical Main Group"""
    A = 'A', 'Alimentary tract and metabolism'
    B = 'B', 'Blood and blood forming organs'
    C = 'C', 'Cardiovascular system'
    D = 'D', 'Dermatologicals'
    G = 'G', 'Genito-urinary system and sex hormones'
    H = 'H', 'Systemic hormonal preparations'
    J = 'J', 'Antiinfectives for systemic use'
    L = 'L', 'Antineoplastic and immunomodulating agents'
    M = 'M', 'Musculo-skeletal system'
    N = 'N', 'Nervous system'
    P = 'P', 'Antiparasitic products, insecticides and repellents'
    R = 'R', 'Respiratory system'
    S = 'S', 'Sensory organs'
    V = 'V', 'Various'


class UKClassification(models.TextChoices):
    """UK Medicine Classification"""
    POM = 'POM', 'Prescription Only Medicine'
    P = 'P', 'Pharmacy Medicine'
    GSL = 'GSL', 'General Sales List'


class DosageForm(models.TextChoices):
    """Common dosage forms"""
    TABLET = 'TABLET', 'Tablet'
    CAPSULE = 'CAPSULE', 'Capsule'
    LIQUID = 'LIQUID', 'Liquid/Solution'
    SYRUP = 'SYRUP', 'Syrup'
    INJECTION = 'INJECTION', 'Injection'
    CREAM = 'CREAM', 'Cream/Ointment'
    INHALER = 'INHALER', 'Inhaler'
    DROPS = 'DROPS', 'Drops'
    PATCH = 'PATCH', 'Transdermal Patch'
    SUPPOSITORY = 'SUPPOSITORY', 'Suppository'
    POWDER = 'POWDER', 'Powder'
    OTHER = 'OTHER', 'Other'


class Medicine(models.Model):
    """
    Master medicine catalog - platform managed.

    All medicines available in the pharmacy mall are registered here.
    Individual pharmacies reference this catalog for their inventory.
    """

    # Primary Key
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        help_text="Unique identifier for the medicine"
    )

    # Basic Information
    name = models.CharField(
        max_length=255,
        db_index=True,
        help_text="Medicine name (can be brand or generic)"
    )

    generic_name = models.CharField(
        max_length=255,
        db_index=True,
        help_text="Generic/International Non-proprietary Name (INN)"
    )

    brand_name = models.CharField(
        max_length=255,
        blank=True,
        help_text="Brand/trade name (if applicable)"
    )

    # ATC Classification (WHO Standard)
    atc_code = models.CharField(
        max_length=7,
        unique=True,
        db_index=True,
        help_text="7-character ATC code (e.g., 'J01CR02' for Amoxicillin + Clavulanic acid)"
    )

    atc_level1 = models.CharField(
        max_length=1,
        choices=ATCLevel1.choices,
        help_text="ATC Level 1 - Anatomical main group"
    )

    atc_level2 = models.CharField(
        max_length=100,
        help_text="ATC Level 2 - Therapeutic subgroup"
    )

    atc_level3 = models.CharField(
        max_length=100,
        blank=True,
        help_text="ATC Level 3 - Pharmacological subgroup"
    )

    atc_level4 = models.CharField(
        max_length=100,
        blank=True,
        help_text="ATC Level 4 - Chemical subgroup"
    )

    atc_level5 = models.CharField(
        max_length=255,
        blank=True,
        help_text="ATC Level 5 - Chemical substance"
    )

    # UK Classification
    uk_classification = models.CharField(
        max_length=3,
        choices=UKClassification.choices,
        db_index=True,
        help_text="UK medicine classification category"
    )

    # Controlled Substances
    controlled_substance = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Whether this is a controlled/scheduled substance"
    )

    controlled_schedule = models.CharField(
        max_length=10,
        blank=True,
        help_text="Controlled substance schedule (e.g., 'Schedule II', 'CD 2')"
    )

    # Product Identification
    gtin = models.CharField(
        max_length=14,
        unique=True,
        db_index=True,
        help_text="Global Trade Item Number (barcode identifier)"
    )

    ema_authorization = models.CharField(
        max_length=100,
        blank=True,
        help_text="EMA Marketing Authorization Number"
    )

    marketing_authorization_holder = models.CharField(
        max_length=255,
        blank=True,
        help_text="Company holding marketing authorization"
    )

    # Dosage & Form
    dosage_form = models.CharField(
        max_length=20,
        choices=DosageForm.choices,
        help_text="Pharmaceutical dosage form"
    )

    strength = models.CharField(
        max_length=100,
        help_text="Strength/potency (e.g., '500mg', '10mg/ml')"
    )

    unit_of_measure = models.CharField(
        max_length=20,
        default='unit',
        help_text="Unit of measure (e.g., 'tablet', 'ml', 'capsule')"
    )

    # Active Ingredients
    active_ingredients = models.JSONField(
        help_text="List of active pharmaceutical ingredients: [{name: 'Amoxicillin', strength: '500mg'}, ...]"
    )

    excipients = models.JSONField(
        default=list,
        blank=True,
        help_text="List of inactive ingredients/excipients"
    )

    # Clinical Information
    indications = models.TextField(
        help_text="Therapeutic indications - what the medicine is used for"
    )

    contraindications = models.TextField(
        help_text="Situations where medicine should not be used"
    )

    warnings = models.TextField(
        blank=True,
        help_text="Special warnings and precautions"
    )

    side_effects = models.TextField(
        blank=True,
        help_text="Common and serious adverse reactions"
    )

    interactions = models.TextField(
        blank=True,
        help_text="Drug-drug and drug-food interactions"
    )

    dosage_instructions = models.TextField(
        blank=True,
        help_text="Standard dosing information"
    )

    # Prescription Requirements
    requires_prescription = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Whether prescription is required (derived from uk_classification)"
    )

    requires_pharmacist_consultation = models.BooleanField(
        default=False,
        help_text="Whether pharmacist consultation is mandatory before dispensing"
    )

    requires_identity_verification = models.BooleanField(
        default=False,
        help_text="Whether customer identity verification is required (for controlled substances)"
    )

    max_quantity_per_order = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        help_text="Maximum quantity allowed in single order (compliance limit)"
    )

    max_quantity_per_month = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        help_text="Maximum quantity allowed per month (for controlled substances)"
    )

    # Storage & Handling
    storage_conditions = models.CharField(
        max_length=255,
        default='Store in a cool, dry place',
        help_text="Storage temperature and conditions"
    )

    requires_refrigeration = models.BooleanField(
        default=False,
        help_text="Whether medicine requires refrigeration"
    )

    shelf_life_months = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        help_text="Shelf life in months"
    )

    # Regulatory Status
    is_active = models.BooleanField(
        default=True,
        db_index=True,
        help_text="Whether medicine is currently approved and available"
    )

    approval_date = models.DateField(
        null=True,
        blank=True,
        help_text="Regulatory approval date"
    )

    withdrawal_date = models.DateField(
        null=True,
        blank=True,
        help_text="Market withdrawal date (if discontinued)"
    )

    withdrawal_reason = models.TextField(
        blank=True,
        help_text="Reason for market withdrawal"
    )

    # Product Images & Documents
    image_url = models.URLField(
        blank=True,
        help_text="Product image URL"
    )

    package_leaflet_url = models.URLField(
        blank=True,
        help_text="URL to patient information leaflet (PIL)"
    )

    spc_url = models.URLField(
        blank=True,
        help_text="URL to Summary of Product Characteristics (SmPC)"
    )

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_medicines'
    )

    # Search & SEO
    search_keywords = models.TextField(
        blank=True,
        help_text="Additional search keywords for findability"
    )

    class Meta:
        db_table = 'medicines'
        verbose_name = 'Medicine'
        verbose_name_plural = 'Medicines'
        ordering = ['name']
        indexes = [
            models.Index(fields=['atc_code']),
            models.Index(fields=['uk_classification']),
            models.Index(fields=['gtin']),
            models.Index(fields=['is_active']),
            models.Index(fields=['generic_name']),
            models.Index(fields=['controlled_substance']),
            GinIndex(fields=['active_ingredients']),  # JSONB index for fast lookups
        ]

    def __str__(self):
        return f"{self.name} ({self.strength}) - {self.atc_code}"

    def clean(self):
        """Validation logic"""
        from django.core.exceptions import ValidationError

        # Auto-set prescription requirement based on classification
        if self.uk_classification == UKClassification.POM:
            self.requires_prescription = True
        elif self.uk_classification in [UKClassification.P, UKClassification.GSL]:
            self.requires_prescription = False

        # Controlled substances must require prescription and identity verification
        if self.controlled_substance:
            self.requires_prescription = True
            self.requires_identity_verification = True
            self.requires_pharmacist_consultation = True

            if not self.controlled_schedule:
                raise ValidationError({
                    'controlled_schedule': 'Controlled substances must have a schedule specified'
                })

        # POM medicines should require pharmacist consultation
        if self.uk_classification == UKClassification.POM:
            self.requires_pharmacist_consultation = True

    def save(self, *args, **kwargs):
        """Pre-save processing"""
        self.clean()
        super().save(*args, **kwargs)

    @property
    def is_otc(self):
        """Over-the-counter medicine (P or GSL)"""
        return self.uk_classification in [UKClassification.P, UKClassification.GSL]

    @property
    def is_prescription_only(self):
        """Prescription-only medicine"""
        return self.uk_classification == UKClassification.POM

    def get_primary_active_ingredient(self):
        """Get first/primary active ingredient"""
        if self.active_ingredients and len(self.active_ingredients) > 0:
            return self.active_ingredients[0].get('name', '')
        return ''


class MedicineInteraction(models.Model):
    """
    Drug-drug interactions between medicines.
    Used for safety checking during prescription verification.
    """

    medicine_a = models.ForeignKey(
        Medicine,
        on_delete=models.CASCADE,
        related_name='interactions_as_a'
    )

    medicine_b = models.ForeignKey(
        Medicine,
        on_delete=models.CASCADE,
        related_name='interactions_as_b'
    )

    interaction_type = models.CharField(
        max_length=20,
        choices=[
            ('MAJOR', 'Major - Avoid combination'),
            ('MODERATE', 'Moderate - Monitor closely'),
            ('MINOR', 'Minor - Be aware'),
        ],
        help_text="Severity of interaction"
    )

    description = models.TextField(
        help_text="Description of the interaction and clinical significance"
    )

    recommendation = models.TextField(
        help_text="Recommended action (e.g., 'Avoid concurrent use', 'Monitor liver function')"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'medicine_interactions'
        verbose_name = 'Medicine Interaction'
        verbose_name_plural = 'Medicine Interactions'
        unique_together = [['medicine_a', 'medicine_b']]

    def __str__(self):
        return f"{self.medicine_a.name} + {self.medicine_b.name} ({self.interaction_type})"
