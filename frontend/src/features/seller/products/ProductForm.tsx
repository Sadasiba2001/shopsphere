import { useState, type FormEvent } from 'react'

import { APP_NAME } from '../../../config/brand'
import { CategoryOptions } from '../../../components/common/CategoryOptions'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Input, Select, TextArea } from '../../../components/ui/Input'
import { errorMessage, fieldErrorsOf } from '../../../services/api'
import {
  createProduct,
  updateMyProduct,
  uploadProductImage,
  type ProductResult,
} from '../../../services/sellerProductService'
import type { ManagedProduct, ProductInput } from '../../../types'
import { categoryPathLabel } from '../../../utils/categoryTree'
import { EMPTY_IMAGE_SELECTION, type ImageSelection } from '../../../utils/imageFile'
import { useActiveCategories } from '../../common/useActiveCategories'
import { ImageFileField } from './ImageFileField'
import { draftProblem, draftRows, EMPTY_OPTION_DRAFT, optionInputs } from './optionDraft'
import { OptionEditor } from './OptionEditor'

type ProductField =
  | 'category'
  | 'name'
  | 'sku'
  | 'price'
  | 'discount_price'
  | 'brand'
  | 'short_description'
  | 'description'
  | 'initial_quantity'
type ProductValues = Record<ProductField, string>
type ProductErrors = Partial<Record<ProductField, string>>

const EDITABLE_FIELDS: Exclude<ProductField, 'initial_quantity'>[] = [
  'category',
  'name',
  'sku',
  'price',
  'discount_price',
  'brand',
  'short_description',
  'description',
]
const MAX_LENGTHS = { name: 200, sku: 64, brand: 100, short_description: 300, description: 10000 }
const SKU_PATTERN = /^[A-Z0-9][A-Z0-9._-]{0,63}$/
const PRICE_PATTERN = /^\d{1,10}(\.\d{1,2})?$/
const MAX_STOCK_QUANTITY = 1_000_000

function valuesFrom(product: ManagedProduct | null): ProductValues {
  return {
    category: product?.category ? String(product.category.id) : '',
    name: product?.name ?? '',
    sku: product?.sku ?? '',
    price: product?.price ?? '',
    discount_price: product?.discount_price ?? '',
    brand: product?.brand ?? '',
    short_description: product?.short_description ?? '',
    description: product?.description ?? '',
    initial_quantity: '0',
  }
}

function sameAmount(a: string | null | undefined, b: string | null | undefined): boolean {
  if (!a || !b) {
    return !a && !b
  }
  return Number(a) === Number(b)
}

function validate(values: ProductValues, needsStock: boolean, categoryRequired: boolean): ProductErrors {
  const errors: ProductErrors = {}
  const sku = values.sku.trim().toUpperCase()
  if (categoryRequired && !values.category) {
    errors.category = 'Choose a category.'
  }
  if (!values.name.trim()) {
    errors.name = 'Enter the product name.'
  } else if (values.name.trim().length > MAX_LENGTHS.name) {
    errors.name = `Keep the name under ${MAX_LENGTHS.name} characters.`
  }
  if (!sku) {
    errors.sku = 'Enter a SKU.'
  } else if (!SKU_PATTERN.test(sku)) {
    errors.sku = 'Start with a letter or digit. Use only letters, digits, dots, hyphens and underscores.'
  }
  const price = values.price.trim()
  if (!price) {
    errors.price = 'Enter the price.'
  } else if (!PRICE_PATTERN.test(price) || Number(price) < 0.01) {
    errors.price = 'Enter an amount of at least 0.01, with up to 2 decimals.'
  }
  const discount = values.discount_price.trim()
  if (discount) {
    if (!PRICE_PATTERN.test(discount) || Number(discount) < 0.01) {
      errors.discount_price = 'Enter an amount of at least 0.01, with up to 2 decimals.'
    } else if (!errors.price && Number(discount) >= Number(price)) {
      errors.discount_price = 'The discount price must be lower than the price.'
    }
  }
  if (values.brand.trim().length > MAX_LENGTHS.brand) {
    errors.brand = `Keep the brand under ${MAX_LENGTHS.brand} characters.`
  }
  if (values.short_description.trim().length > MAX_LENGTHS.short_description) {
    errors.short_description = `Keep this under ${MAX_LENGTHS.short_description} characters.`
  }
  if (values.description.trim().length > MAX_LENGTHS.description) {
    errors.description = `Keep this under ${MAX_LENGTHS.description} characters.`
  }
  if (needsStock) {
    const quantity = values.initial_quantity.trim()
    if (!/^\d+$/.test(quantity) || Number(quantity) > MAX_STOCK_QUANTITY) {
      errors.initial_quantity = `Enter a whole number from 0 to ${MAX_STOCK_QUANTITY.toLocaleString('en-IN')}.`
    }
  }
  return errors
}

function changesFrom(values: ProductValues, product: ManagedProduct): ProductInput {
  const changes: ProductInput = {}
  if (values.category && Number(values.category) !== product.category?.id) {
    changes.category = Number(values.category)
  }
  const text = (field: 'name' | 'brand' | 'short_description' | 'description') => {
    const value = values[field].trim()
    if (value !== product[field]) {
      changes[field] = value
    }
  }
  text('name')
  text('brand')
  text('short_description')
  text('description')
  const sku = values.sku.trim().toUpperCase()
  if (sku !== product.sku) {
    changes.sku = sku
  }
  if (!sameAmount(values.price.trim(), product.price)) {
    changes.price = values.price.trim()
  }
  const discount = values.discount_price.trim()
  if (!sameAmount(discount, product.discount_price)) {
    changes.discount_price = discount || null
  }
  return changes
}

export interface ImageOutcome {
  error: string | null
}

async function uploadFirstImage(productId: number, image: File): Promise<ImageOutcome> {
  try {
    await uploadProductImage(productId, { image })
    return { error: null }
  } catch (failure) {
    return { error: fieldErrorsOf(failure).image?.[0] ?? errorMessage(failure) }
  }
}

interface ProductFormProps {
  product: ManagedProduct | null
  onSaved: (result: ProductResult, image?: ImageOutcome) => void
  onCancel?: () => void
}

export function ProductForm({ product, onSaved, onCancel }: ProductFormProps) {
  const { categories, categoriesError, categoriesLoading, reloadCategories } = useActiveCategories({ isLeaf: true })
  const [values, setValues] = useState<ProductValues>(() => valuesFrom(product))
  const [errors, setErrors] = useState<ProductErrors>({})
  const [selection, setSelection] = useState<ImageSelection>(EMPTY_IMAGE_SELECTION)
  const [imageError, setImageError] = useState<string | undefined>()
  const [formError, setFormError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const [usesOptions, setUsesOptions] = useState(false)
  const [optionDraft, setOptionDraft] = useState(EMPTY_OPTION_DRAFT)
  const [optionError, setOptionError] = useState<string | null>(null)

  const creating = product === null
  const changes = product ? changesFrom(values, product) : null
  const hasChanges = creating || Object.keys(changes ?? {}).length > 0
  const categoriesLoaded = !categoriesLoading && !categoriesError
  const currentCategory = product?.category ?? null
  const categoryRequired = creating || currentCategory !== null
  const currentCategoryListed = categories.some((category) => category.id === currentCategory?.id)
  const currentCategoryInactive = currentCategory !== null && categoriesLoaded && !currentCategoryListed
  const categoryHelp = currentCategoryInactive
    ? 'The current category is no longer available. The product is hidden until you choose another one.'
    : !categoryRequired
      ? "This product's category was deleted. Choose a new one so customers can find it by category."
      : undefined

  const updateField = (field: ProductField, value: string) => {
    setValues((current) => ({ ...current, [field]: value }))
    setErrors((current) => ({ ...current, [field]: undefined }))
  }

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const validationErrors = validate(values, creating && !usesOptions, categoryRequired)
    const optionRows = draftRows(optionDraft)
    const optionProblem = usesOptions ? draftProblem(optionRows) : null
    setErrors(validationErrors)
    setOptionError(optionProblem)
    setImageError(selection.problem)
    setFormError(null)
    if (Object.keys(validationErrors).length > 0 || optionProblem || selection.problem || !hasChanges) {
      return
    }
    setSaving(true)
    try {
      const result = product
        ? await updateMyProduct(product.id, changes ?? {})
        : await createProduct({
            category: Number(values.category),
            name: values.name.trim(),
            sku: values.sku.trim().toUpperCase(),
            price: values.price.trim(),
            discount_price: values.discount_price.trim() || null,
            brand: values.brand.trim(),
            short_description: values.short_description.trim(),
            description: values.description.trim(),
            ...(usesOptions
              ? { options: optionInputs(optionRows) }
              : { initial_quantity: Number(values.initial_quantity.trim()) }),
          })
      onSaved(result, selection.file ? await uploadFirstImage(result.product.id, selection.file) : undefined)
    } catch (error) {
      const fieldErrors = fieldErrorsOf(error)
      setErrors(
        Object.fromEntries(
          [...EDITABLE_FIELDS, 'initial_quantity'].map((field) => [field, fieldErrors[field]?.[0]]),
        ) as ProductErrors,
      )
      setFormError(errorMessage(error))
      setSaving(false)
    }
  }

  const input = (field: ProductField) => ({
    value: values[field],
    error: errors[field],
    onChange: (event: { target: { value: string } }) => updateField(field, event.target.value),
  })

  return (
    <form onSubmit={handleSubmit} noValidate>
      {categoriesError && (
        <div className="form-field">
          <Alert
            tone="error"
            title="Categories couldn't be loaded."
            action={
              <Button variant="secondary" onClick={reloadCategories}>
                Try again
              </Button>
            }
          >
            {categoriesError}
          </Alert>
        </div>
      )}
      {categoriesLoaded && categories.length === 0 && (
        <div className="form-field">
          <Alert tone="info" title="No categories are available yet.">
            Products need a category. {APP_NAME} adds the categories, so please check back later.
          </Alert>
        </div>
      )}
      <div className={creating ? 'form-columns' : undefined}>
        <div>
          <h3 className="form-section-title">Basics</h3>
          <Input {...input('name')} label="Product name" maxLength={MAX_LENGTHS.name} required autoFocus={creating} />
          <div className="form-grid">
            <Select
              {...input('category')}
              label="Category"
              disabled={categoriesLoading}
              helperText={categoryHelp}
              required={categoryRequired}
            >
              <option value="">{categoriesLoading ? 'Loading categories…' : 'Choose a category'}</option>
              {currentCategory && !currentCategoryListed && (
                <option value={currentCategory.id} disabled>
                  {categoryPathLabel(currentCategory)}
                  {currentCategoryInactive ? ' (inactive)' : ''}
                </option>
              )}
              <CategoryOptions categories={categories} />
            </Select>
            <Input {...input('brand')} label="Brand" maxLength={MAX_LENGTHS.brand} helperText="Optional." />
            <Input
              {...input('sku')}
              label="SKU"
              maxLength={MAX_LENGTHS.sku}
              helperText="Your own stock code, unique within your shop. Saved in capitals."
              required
            />
          </div>
          <h3 className="form-section-title">{creating ? 'Pricing and stock' : 'Pricing'}</h3>
          <div className="form-grid">
            <Input {...input('price')} label="Price (₹)" inputMode="decimal" placeholder="999.00" required />
            <Input
              {...input('discount_price')}
              label="Discount price (₹)"
              inputMode="decimal"
              placeholder="Optional"
              helperText="Leave empty for no discount. Must be lower than the price."
            />
            {creating && !usesOptions && (
              <Input
                {...input('initial_quantity')}
                label="Starting stock"
                type="number"
                inputMode="numeric"
                min={0}
                max={MAX_STOCK_QUANTITY}
                step={1}
                helperText="How many you have now. You can change stock later from Inventory."
              />
            )}
          </div>
          {creating && (
            <label className="checkbox-field">
              <input type="checkbox" checked={usesOptions} onChange={(event) => setUsesOptions(event.target.checked)} />
              <span>This product comes in different sizes or colours</span>
            </label>
          )}
          {usesOptions && (
            <OptionEditor
              draft={optionDraft}
              onChange={(draft) => {
                setOptionDraft(draft)
                setOptionError(null)
              }}
              error={optionError}
              disabled={saving}
            />
          )}
          <h3 className="form-section-title">Description</h3>
          <Input
            {...input('short_description')}
            label="Short description"
            maxLength={MAX_LENGTHS.short_description}
            helperText={`Optional. Shown in product lists. ${values.short_description.length}/${MAX_LENGTHS.short_description}`}
          />
          <TextArea
            {...input('description')}
            label="Full description"
            rows={4}
            maxLength={MAX_LENGTHS.description}
            helperText="Optional."
          />
        </div>
        {creating && (
          <div>
            <h3 className="form-section-title">Main image</h3>
            <ImageFileField
              label="Image file (optional)"
              error={imageError}
              disabled={saving}
              onChange={(selected) => {
                setSelection(selected)
                setImageError(undefined)
              }}
            />
          </div>
        )}
      </div>
      {formError && (
        <div className="form-field">
          <Alert tone="error">{formError}</Alert>
        </div>
      )}
      <div className="form-actions">
        {onCancel && (
          <Button variant="secondary" onClick={onCancel} disabled={saving}>
            Cancel
          </Button>
        )}
        <Button type="submit" loading={saving} disabled={!hasChanges}>
          {creating ? 'Create product' : 'Save changes'}
        </Button>
      </div>
    </form>
  )
}
