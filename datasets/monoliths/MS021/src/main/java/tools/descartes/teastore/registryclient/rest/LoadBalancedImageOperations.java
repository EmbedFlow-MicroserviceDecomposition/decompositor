package tools.descartes.teastore.registryclient.rest;

import java.util.HashMap;
import java.util.List;
import java.util.stream.Collectors;
import java.util.stream.Stream;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import tools.descartes.teastore.entities.ImageSize;
import tools.descartes.teastore.entities.ImageSizePreset;
import tools.descartes.teastore.entities.Product;
import tools.descartes.teastore.image.ImageProvider;
import tools.descartes.teastore.image.setup.SetupController;
import tools.descartes.teastore.registryclient.RegistryClient;
import tools.descartes.teastore.registryclient.Service;

/**
 * In-process calls into the image module; empty results if it is not ready or fails.
 */
public final class LoadBalancedImageOperations {

  private static final Logger LOG = LoggerFactory.getLogger(LoadBalancedImageOperations.class);

  private LoadBalancedImageOperations() {
  }

  private static boolean available() {
    return RegistryClient.getClient().isAvailable(Service.IMAGE);
  }

  public static String getProductImage(Product product) {
    return getProductImage(product, ImageSizePreset.FULL.getSize());
  }

  public static String getProductImage(Product product, ImageSize size) {
    return getProductImages(Stream.of(product).collect(Collectors.toList()), size)
        .getOrDefault(product.getId(), "");
  }

  public static HashMap<Long, String> getProductPreviewImages(List<Product> products) {
    return getProductImages(products, ImageSizePreset.PREVIEW.getSize());
  }

  public static HashMap<Long, String> getProductImages(List<Product> products, ImageSize size) {
    HashMap<Long, ImageSize> img = new HashMap<>();
    for (Product p : products) {
      img.put(p.getId(), ImageSize.parseImageSize(size.toString()));
    }
    if (!available()) {
      return new HashMap<>();
    }
    try {
      return new HashMap<>(ImageProvider.IP.getProductImages(img));
    } catch (RuntimeException e) {
      LOG.error("Could not load product images", e);
      return new HashMap<>();
    }
  }

  public static String getWebImage(String name, ImageSize size) {
    return getWebImages(Stream.of(name).collect(Collectors.toList()), size).getOrDefault(name, "");
  }

  public static HashMap<String, String> getWebImages(List<String> names, ImageSize size) {
    HashMap<String, ImageSize> img = new HashMap<>();
    for (String name : names) {
      img.put(name, ImageSize.parseImageSize(size.toString()));
    }
    if (!available()) {
      return new HashMap<>();
    }
    try {
      return new HashMap<>(ImageProvider.IP.getWebUIImages(img));
    } catch (RuntimeException e) {
      LOG.error("Could not load web images", e);
      return new HashMap<>();
    }
  }

  /**
   * Regenerates all images.
   */
  public static void regenerateImages() {
    if (available()) {
      SetupController.SETUP.reconfiguration();
    }
  }

  /**
   * Whether image generation has finished.
   * @return false if the module is not ready
   */
  public static boolean isFinished() {
    return available() && SetupController.SETUP.isFinished();
  }
}
