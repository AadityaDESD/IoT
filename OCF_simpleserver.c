/******************************************************************
 *
 * Copyright (c) 2016 Intel Corporation
 *
 * Licensed under the Apache License, Version 2.0 (the "License"),
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *      http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 *
 ******************************************************************/


#include "oc_core_res.h"
#include "config.h"
#include "oc_api.h"
#include "oc_config.h"
#include "port/oc_clock.h"
#include "oc_log.h"
#include "oc_endpoint.h"
#include <pthread.h>
#include <signal.h>
#include <stdio.h>

static pthread_mutex_t mutex;
static pthread_cond_t cv;

static bool quit = false;

static bool state = false;
static int power = 0;
static oc_string_t name;
static bool g_binaryswitch_value = false;

static int
app_init(void)
{
  int ret = oc_init_platform("Intel", NULL, NULL);

  #ifdef OC_HAS_IPV4
  ret |= oc_add_device_with_protocol_bindings("/oic/d", "oic.d.virtual", "Virtual Device",
                                              "ocf.1.0.0", "ocf.res.1.0.0", NULL, NULL,
                                              OC_PROTOCOL_IPV4);
#else
  ret |= oc_add_device("/oic/d", "oic.d.virtual", "Virtual Device",
                       "ocf.1.0.0", "ocf.res.1.0.0", NULL, NULL);
#endif

  if (ret != 0){
    printf("app_init failed (ret = %d\n)", ret);
    } else {
      printf("app_init succeeded\n");

    }

  return ret;

  //ret |= oc_add_device("/oic/d", "oic.d.light", "Lamp", "ocf.1.0.0",
  //                     "ocf.res.1.0.0", NULL, NULL);
 // oc_new_string(&name, "John's Light", 12);
//  oc_set_protocol_binding(OC_IPV4);
 // return ret;
}

static void
get_binaryswitch(oc_request_t *request, oc_interface_mask_t interfaces,
                 void *user_data)
{
  (void)user_data; /* not used */
  OC_PRINTF("get_binaryswitch: interface %d\n", interfaces);
  oc_rep_start_root_object();
  switch (interfaces) {
  case OC_IF_BASELINE:
    OC_PRINTF("   Adding Baseline info\n");
    oc_process_baseline_interface(request->resource);
    /* fall through */
  case OC_IF_A:
    /* property "value" */
    oc_rep_set_boolean(root, value, g_binaryswitch_value);
    OC_PRINTF("   value : %d\n", g_binaryswitch_value); /* not handled value */
    break;
  default:
    break;
  }
  oc_rep_end_root_object();
 
  oc_send_response(request, OC_STATUS_OK);
}

static void
post_binaryswitch(oc_request_t *request, oc_interface_mask_t interfaces,
                  void *user_data)
{
  (void)interfaces;
  (void)user_data;
  bool error_state = false;
  OC_PRINTF("post_binaryswitch:\n");
  oc_rep_t *rep = request->request_payload;
  /* loop over the request document to check if all inputs are ok */
  while (rep != NULL) {
    OC_PRINTF("key: (check) %s \n", oc_string(rep->name));
    if (memcmp(oc_string(rep->name), "value", 5) == 0) {
      /* property "value" of type boolean exist in payload */
      if (rep->type != OC_REP_BOOL) {
        error_state = true;
        OC_PRINTF("   property 'value' is not of type bool %d \n", rep->type);
      }
    }

    rep = rep->next;
  }
  /* if the input is ok, then process the input document and assign the global
   * variables */
  if (error_state == false) {
    /* loop over all the properties in the input document */
    oc_rep_t *rep = request->request_payload;
    while (rep != NULL) {
      OC_PRINTF("key: (assign) %s \n", oc_string(rep->name));
      /* no error: assign the variables */
      if (memcmp(oc_string(rep->name), "value", 5) == 0) {
        /* assign "value" */
        g_binaryswitch_value = rep->value.boolean;
      }
      rep = rep->next;
    }
    /* set the response */
    OC_PRINTF("Set response \n");
    oc_rep_start_root_object();
    oc_rep_set_boolean(root, value, g_binaryswitch_value);
    oc_rep_end_root_object();

    oc_send_response(request, OC_STATUS_CHANGED);
  } else {
    /* TODO: add error response, if any */
    // oc_send_response(request, OC_STATUS_NOT_MODIFIED);
    oc_send_diagnostic_message(request, "Test Diagnostic Response", 24,
                               OC_STATUS_BAD_REQUEST);
  }
}
static void
get_light(oc_request_t *request, oc_interface_mask_t iface_mask,
          void *user_data)
{
  (void)user_data;
  ++power;

  OC_PRINTF("GET_light:\n");
  oc_rep_start_root_object();
  switch (iface_mask) {
  case OC_IF_BASELINE:
    oc_process_baseline_interface(request->resource);
  /* fall through */
  case OC_IF_RW:
    oc_rep_set_boolean(root, state, state);
    oc_rep_set_int(root, power, power);
    oc_rep_set_text_string(root, name, oc_string(name));
    break;
  default:
    break;
  }
  oc_rep_end_root_object();
  oc_send_response(request, OC_STATUS_OK);
}

static void
post_light(oc_request_t *request, oc_interface_mask_t iface_mask,
           void *user_data)
{
  (void)iface_mask;
  (void)user_data;
  OC_PRINTF("POST_light:\n");
  oc_rep_t *rep = request->request_payload;
  while (rep != NULL) {
    OC_PRINTF("key: %s ", oc_string(rep->name));
    switch (rep->type) {
    case OC_REP_BOOL:
      state = rep->value.boolean;
      OC_PRINTF("value: %d\n", state);
      break;
    case OC_REP_INT:
      power = (int)rep->value.integer;
      OC_PRINTF("value: %d\n", power);
      break;
    case OC_REP_STRING:
      oc_free_string(&name);
      oc_new_string(&name, oc_string(rep->value.string),
                    oc_string_len(rep->value.string));
      break;
    default:
      oc_send_response(request, OC_STATUS_BAD_REQUEST);
      return;
      break;
    }
    rep = rep->next;
  }
  oc_send_response(request, OC_STATUS_CHANGED);
}
static void
put_light(oc_request_t *request, oc_interface_mask_t iface_mask,
          void *user_data)
{
  (void)iface_mask;
  (void)user_data;
  post_light(request, iface_mask, user_data);
}

static void
get_virtual1_handler(oc_request_t *req, oc_interface_mask_t iface, void *user_data)
{
  (void)iface;
  (void)user_data;
  oc_rep_start_root_object();
  oc_rep_set_text_string(root, value, "Virtual1 is alive");
  oc_rep_end_root_object();
  oc_send_response(req, OC_STATUS_OK);
  printf("GET request received for /virtual1\n");
}


static void get_virtual2_handler(oc_request_t *req, oc_interface_mask_t iface, void *user_data)
{
  (void)iface;
  (void)user_data;
  oc_rep_start_root_object();
  oc_rep_set_text_string(root, value, "Virtual2 is alive");
  oc_rep_end_root_object();
  oc_send_response(req, OC_STATUS_OK);
  printf("GET request received for /virtual2\n");
}

static void get_virtual3_handler(oc_request_t *req, oc_interface_mask_t iface, void *user_data)
{
  (void)iface;
  (void)user_data;
  oc_rep_start_root_object();
  oc_rep_set_text_string(root, value, "Virtual3 reporting in");
  oc_rep_end_root_object();
  oc_send_response(req, OC_STATUS_OK);
  printf("GET request received for /virtual3\n");
}

static void get_virtual4_handler(oc_request_t *req, oc_interface_mask_t iface, void *user_data)
{
  (void)iface;
  (void)user_data;
  oc_rep_start_root_object();
  oc_rep_set_text_string(root, value, "Virtual4 is operational");
  oc_rep_end_root_object();
  oc_send_response(req, OC_STATUS_OK);
  printf("GET request received for /virtual4\n");
}

static void get_virtual5_handler(oc_request_t *req, oc_interface_mask_t iface, void *user_data)
{
  (void)iface;
  (void)user_data;
  oc_rep_start_root_object();
  oc_rep_set_text_string(root, value, "Virtual5 ready and running");
  oc_rep_end_root_object();
  oc_send_response(req, OC_STATUS_OK);
  printf("GET request received for /virtual5\n");
}

/*static void
get_virtual(oc_request_t *request, oc_interface_mask_t interface, void *user_data)
{
  (void)interface;
  (void)user_data;
  
  oc_rep_start_root_object();
  oc_rep_set_boolean(root, value, true); // default dummy value
  oc_rep_end_root_object();
  oc_send_response(request, OC_STATUS_OK);
}*/

/*static void
post_virtual(oc_request_t *request, oc_interface_mask_t interface, void *user_data)
{
  (void)interface;
  (void)user_data;
  
  bool value = false;
  oc_rep_t *rep = request->request_payload;
  while (rep != NULL) {
    if (strcmp(oc_string(rep->name), "value") == 0 && rep->type == OC_REP_BOOL) {
      value = rep->value.boolean;
      printf("Virtual device received value: %d\n", value);
    }
    rep = rep->next;
  }
  oc_send_response(request, OC_STATUS_CHANGED);
}*/


static void
get_hello(oc_request_t *request, oc_interface_mask_t interfaces, void *user_data)
{
  (void)interfaces;
  (void)user_data;
  const char *response = "Hello, CoAP!";
  oc_rep_begin_root_object();
  oc_rep_set_text_string(root, message, response);
  oc_rep_end_root_object();
  oc_send_response(request, OC_STATUS_OK);
}

static void
handle_register_post(oc_request_t *request, oc_interface_mask_t interface, void *user_data)
{
  
  (void)interface;
  (void)user_data;

  printf("POST /register received\n");

    printf(" Received POST on /register (not parsing payload)\n");

  

  const uint8_t *payload = NULL;
  size_t size = 0;
  oc_content_format_t content_format;

  printf("Getting raw payload with oc_get_request_payload_raw...\n");
  if (!oc_get_request_payload_raw(request, &payload, &size, &content_format) || !payload || size == 0) {
    printf("Failed to retrieve payload.\n");
    oc_send_response(request, OC_STATUS_BAD_REQUEST);
    return;
  }

  printf("Content format: %d\n", content_format);
  
  printf("Payload: %.*s\n", (int)size, (const char *)payload);
  
  char device_id[64] = {0};
  char type[64] = {0};

  // crude parsing — replace with JSON parser if needed
  sscanf((const char *)payload, "{\"device_id\":\"%63[^\"]\",\"type\":\"%63[^\"]\"}", device_id, type);

  printf("Registering virtual device: ID=%s, type=%s\n", device_id, type);

  char uri[80];
  snprintf(uri, sizeof(uri), "/virtual/%s", device_id);
  

  /*oc_resource_t *res = oc_new_resource(NULL, uri, 1, 0);
  oc_resource_bind_resource_type(res, "oic.r.switch.binary");
  oc_resource_set_default_interface(res, OC_IF_A);
  oc_resource_bind_resource_interface(res, OC_IF_A);
  oc_resource_set_discoverable(res, true);
  oc_resource_set_request_handler(res, OC_GET, get_virtual, NULL);
  oc_resource_set_request_handler(res, OC_POST, post_virtual, NULL);
  oc_add_resource(res);*/

  oc_send_response(request, OC_STATUS_CHANGED);
}

/*static void
get_core_handler(oc_request_t *req, oc_interface_mask_t iface, void *user_data)
{
  (void)iface;
  (void)user_data;

  printf("GET /.well-known/core received (manual handler)\n");

  oc_rep_start_root_object();
  oc_rep_set_text_string(root, value, "Discovery not yet linked to /oic/res");
  oc_rep_end_root_object();

  oc_send_response(req, OC_STATUS_OK);
}*/


static void
register_resources(void)
{

  printf("Registering resources...\n");
  printf("Resources registered:\n");

  oc_add_resource(oc_core_get_resource_by_index(OCF_P, 0));
  oc_add_resource(oc_core_get_resource_by_index(OCF_D, 0)); 
  

  oc_resource_t *core_res = oc_core_get_resource_by_index(OCF_RES, 0);
if (core_res != NULL) {
    printf("Found core resource: %s\n", oc_string(core_res->uri));
    oc_add_resource(core_res);
   
}

  oc_add_resource(oc_core_get_resource_by_index(OCF_RES, 0));
  //oc_add_resource(oc_core_get_resource_by_index(OCF_RES));

  //oc_create_discovery_resource();

    /*oc_resource_t *core_alias = oc_new_resource(NULL, "/.well-known/core", 1, 0);
    oc_resource_bind_resource_type(core_alias, "oic.wk.res");
    oc_resource_set_default_interface(core_alias, OC_IF_BASELINE);
    oc_resource_bind_resource_interface(core_alias, OC_IF_BASELINE);
    oc_resource_set_discoverable(core_alias, true);
    oc_resource_set_request_handler(core_alias, OC_GET, get_core_handler, NULL);
    oc_add_resource(core_alias);*/

    printf("Adding /register\n");
    
   
    
    oc_resource_t *res_register = oc_new_resource(NULL, "/register", 1, 0);
    oc_resource_set_default_interface(res_register, OC_IF_BASELINE);
    oc_resource_bind_resource_interface(res_register, OC_IF_BASELINE);
    oc_resource_bind_resource_type(res_register, "oic.r.register");
    oc_resource_set_discoverable(res_register, true);
    oc_resource_set_request_handler(res_register, OC_POST, handle_register_post, NULL);
    oc_add_resource(res_register);

   oc_resource_t *res_virtual2 = oc_new_resource(NULL, "/virtual2", 1, 0);
   oc_resource_bind_resource_type(res_virtual2, "oic.r.virtual");
   oc_resource_bind_resource_interface(res_virtual2, OC_IF_R);
   oc_resource_set_default_interface(res_virtual2, OC_IF_R);
   oc_resource_set_discoverable(res_virtual2, true);
   oc_resource_set_request_handler(res_virtual2, OC_GET, get_virtual2_handler, NULL);
   oc_add_resource(res_virtual2);

   oc_resource_t *res_virtual3 = oc_new_resource(NULL, "/virtual3", 1, 0);
   oc_resource_bind_resource_type(res_virtual3, "oic.r.virtual");
   oc_resource_bind_resource_interface(res_virtual3, OC_IF_R);
   oc_resource_set_default_interface(res_virtual3, OC_IF_R);
   oc_resource_set_discoverable(res_virtual3, true);
   oc_resource_set_request_handler(res_virtual3, OC_GET, get_virtual3_handler, NULL);
   oc_add_resource(res_virtual3);

   oc_resource_t *res_virtual4 = oc_new_resource(NULL, "/virtual4", 1, 0);
   oc_resource_bind_resource_type(res_virtual4, "oic.r.virtual");
   oc_resource_bind_resource_interface(res_virtual4, OC_IF_R);
   oc_resource_set_default_interface(res_virtual4, OC_IF_R);
   oc_resource_set_discoverable(res_virtual4, true);
   oc_resource_set_request_handler(res_virtual4, OC_GET, get_virtual4_handler, NULL);
   oc_add_resource(res_virtual4);

   oc_resource_t *res_virtual5 = oc_new_resource(NULL, "/virtual5", 1, 0);
   oc_resource_bind_resource_type(res_virtual5, "oic.r.virtual");
   oc_resource_bind_resource_interface(res_virtual5, OC_IF_R);
   oc_resource_set_default_interface(res_virtual5, OC_IF_R);
   oc_resource_set_discoverable(res_virtual5, true);
   oc_resource_set_request_handler(res_virtual5, OC_GET, get_virtual5_handler, NULL);
   oc_add_resource(res_virtual5);


   oc_resource_t *res_hello = oc_new_resource(NULL, "/hello", 1, 0);
   oc_resource_bind_resource_type(res_hello, "core.hello");
   oc_resource_set_default_interface(res_hello, OC_IF_R);
   oc_resource_bind_resource_interface(res_hello, OC_IF_R);
   oc_resource_set_discoverable(res_hello, true);
   oc_resource_set_request_handler(res_hello, OC_GET, get_hello, NULL);
   oc_add_resource(res_hello); 
  

  oc_resource_t *res_virtual1 = oc_new_resource(NULL, "/virtual1", 1, 0);
  oc_resource_bind_resource_type(res_virtual1, "oic.r.virtual");
  oc_resource_bind_resource_interface(res_virtual1, OC_IF_R);
  oc_resource_set_default_interface(res_virtual1, OC_IF_R);
  oc_resource_set_discoverable(res_virtual1, true);
  oc_resource_set_request_handler(res_virtual1, OC_GET, get_virtual1_handler, NULL);
  oc_add_resource(res_virtual1);

  oc_resource_t *res = oc_new_resource(NULL, "/a/light", 2, 0);
  oc_resource_bind_resource_type(res, "core.light");
  oc_resource_bind_resource_type(res, "core.brightlight");
  oc_resource_bind_resource_interface(res, OC_IF_RW);
  oc_resource_set_default_interface(res, OC_IF_RW);
  oc_resource_set_discoverable(res, true);
  oc_resource_set_periodic_observable(res, 1);
  oc_resource_set_request_handler(res, OC_GET, get_light, NULL);
  oc_resource_set_request_handler(res, OC_PUT, put_light, NULL);
  oc_resource_set_request_handler(res, OC_POST, post_light, NULL);
  oc_add_resource(res);

  oc_resource_t *res_binaryswitch =
    oc_new_resource("Binary Switch", "/binaryswitch", 1, 0);
  oc_resource_bind_resource_type(res_binaryswitch, "oic.r.switch.binary");
  oc_resource_bind_resource_interface(res_binaryswitch, OC_IF_A);
  oc_resource_set_default_interface(res_binaryswitch, OC_IF_A);
  oc_resource_set_discoverable(res_binaryswitch, true);
  oc_resource_set_periodic_observable(res_binaryswitch, 1);
  oc_resource_set_request_handler(res_binaryswitch, OC_GET, get_binaryswitch,
                                  NULL);
  oc_resource_set_request_handler(res_binaryswitch, OC_POST, post_binaryswitch,
                                  NULL);
  oc_add_resource(res_binaryswitch);
}

#ifdef OC_SECURITY
static void
random_pin_cb(const unsigned char *pin, size_t pin_len, void *data)
{
  (void)data;
  OC_PRINTF("\n\nRandom PIN: %.*s\n\n", (int)pin_len, pin);
}
#endif /* OC_SECURITY */

static void
signal_event_loop(void)
{
  pthread_cond_signal(&cv);
}

static void
handle_signal(int signal)
{
  (void)signal;
  quit = true;
  signal_event_loop();
}

static bool
init(void)
{
  struct sigaction sa;
  sigfillset(&sa.sa_mask);
  sa.sa_flags = 0;
  sa.sa_handler = handle_signal;
  sigaction(SIGINT, &sa, NULL);

  int err = pthread_mutex_init(&mutex, NULL);
  if (err != 0) {
    OC_PRINTF("ERROR: pthread_mutex_init failed (error=%d)!\n", err);
    return false;
  }
  pthread_condattr_t attr;
  err = pthread_condattr_init(&attr);
  if (err != 0) {
    OC_PRINTF("ERROR: pthread_condattr_init failed (error=%d)!\n", err);
    pthread_mutex_destroy(&mutex);
    return false;
  }
  err = pthread_condattr_setclock(&attr, CLOCK_MONOTONIC);
  if (err != 0) {
    OC_PRINTF("ERROR: pthread_condattr_setclock failed (error=%d)!\n", err);
    pthread_condattr_destroy(&attr);
    pthread_mutex_destroy(&mutex);
    return false;
  }
  err = pthread_cond_init(&cv, &attr);
  if (err != 0) {
    OC_PRINTF("ERROR: pthread_cond_init failed (error=%d)!\n", err);
    pthread_condattr_destroy(&attr);
    pthread_mutex_destroy(&mutex);
    return false;
  }
  pthread_condattr_destroy(&attr);
  return true;
}

static void
deinit(void)
{
  pthread_cond_destroy(&cv);
  pthread_mutex_destroy(&mutex);
}

static void
run_loop(void)
{
  oc_clock_time_t next_event_mt;
  while (!quit) {
    printf("Polling...\n");
    next_event_mt = oc_main_poll_v1();
    pthread_mutex_lock(&mutex);
    if (next_event_mt == 0) {
      pthread_cond_wait(&cv, &mutex);
    } else {
      struct timespec next_event = { 1, 0 };
      oc_clock_time_t next_event_cv;
      if (oc_clock_monotonic_time_to_posix(next_event_mt, CLOCK_MONOTONIC,
                                           &next_event_cv)) {
        next_event = oc_clock_time_to_timespec(next_event_cv);
      }
      pthread_cond_timedwait(&cv, &mutex, &next_event);
    }
    pthread_mutex_unlock(&mutex);
  }
}

int main(void){

 
printf("=== SimpleServer started ===\n");

//oc_set_device_protocol_binding(OC_IPV6); 

 if (!init()) {
    return -1;
  }
oc_set_factory_presets_cb(NULL, NULL);  // Optional: if you don’t use credentials
oc_set_con_res_announced(true);
  static const oc_handler_t handler = {
    .init = app_init,
    .signal_event_loop = signal_event_loop,
    .register_resources = register_resources,
  };

#ifdef OC_STORAGE
  oc_storage_config("./simpleserver_creds");
#endif /* OC_STORAGE */

#ifdef OC_SECURITY
  oc_set_random_pin_callback(random_pin_cb, NULL);
#endif

//oc_set_network_interface("lo");
//oc_set_register_resources_cb(register_resources);


  int ret = oc_main_init(&handler);
  if (ret < 0) {
    printf("oc_main_init failed with code : %d\n", ret);

    deinit();
    return ret;
  }
  
  run_loop();
  oc_main_shutdown();
  oc_free_string(&name);
  deinit();
  return 0;
    
}
